"""Local embedding inference for passages and queries."""

from itertools import batched
from pathlib import Path

from utils.common.guards import shield_operation
from utils.common.settings import integer_setting


def load_embedding_model(directory):
    """Load the local tokenizer and embedding model for shared inference."""
    directory = Path(directory)
    tokenizer_path, model_path = directory / 'tokenizer.json', directory / 'model.onnx'
    if not tokenizer_path.is_file() or not model_path.is_file():
        raise FileNotFoundError('Local tokenizer and model artifacts are required')

    import onnxruntime
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    tokenizer.no_padding()
    tokenizer.no_truncation()
    # Load the inference model and set it to run by CPU.
    session = onnxruntime.InferenceSession(str(model_path), providers=['CPUExecutionProvider'])
    # Session metadata.
    inputs = session.get_inputs()
    names = {item.name for item in inputs}
    if not {'input_ids', 'attention_mask'} <= names <= {'input_ids', 'attention_mask', 'token_type_ids'}:
        raise ValueError('Unexpected embedding model inputs')
    if any(item.type != 'tensor(int64)' or len(item.shape) != 2 for item in inputs):
        raise ValueError('Unexpected embedding model input shape or type')
    output, = session.get_outputs()
    if len(output.shape) not in (2, 3) or output.shape[-1] != 384 or output.type != 'tensor(float)':
        raise ValueError('Unexpected embedding model output')
    return dict(tokenizer=tokenizer, session=session)


async def embed_texts(resources, texts):
    """Embed passages or queries with bounded batch size and one active native call."""
    if not texts:
        return []
    if resources.get('session') is None or resources.get('tokenizer') is None:
        raise RuntimeError('Embedding model unavailable')
    vectors = []
    # Bound the size of each shared inference call.
    for batch in batched(texts, integer_setting('EMBEDDING_BATCH_SIZE')):
        async with resources['inference_lock']:
            vectors.extend(await shield_operation(_embed_batch, resources, batch))
    return vectors


def _embed_batch(resources, texts):
    """Encode one small batch through the native embedding model."""
    import numpy as np

    tokenizer, session = resources['tokenizer'], resources['session']
    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError('Embedding inputs must be nonempty text')
    # add special tokens make sure structrual tokens like CLS count.
    encodings = tokenizer.encode_batch(list(texts), add_special_tokens=True)
    # Longest text in the batch.
    width = max(len(item.ids) for item in encodings)
    if width > 512:
        raise ValueError('Embedding input exceeds 512 tokens')

    pad_id = tokenizer.token_to_id('[PAD]') or 0
    # Pad each text to the same length so they can be embedded together.
    for item in encodings:
        item.pad(width, pad_id=pad_id)
    attributes = dict(input_ids='ids', attention_mask='attention_mask', token_type_ids='type_ids')
    inputs = {input.name: np.asarray([getattr(encoded, attributes[input.name]) for encoded in encodings], dtype=np.int64)
              for input in session.get_inputs()}
    output, = session.run([session.get_outputs()[0].name], inputs)
    if output.ndim == 3:
        output = output[:, 0, :]
    if output.shape != (len(texts), 384) or not np.isfinite(output).all():
        raise ValueError('Invalid embedding model output')
    norms = np.linalg.norm(output, axis=1)
    if not np.isfinite(norms).all() or (norms == 0).any():
        raise ValueError('Invalid embedding norm')
    # Normalize.
    return (output / norms[:, None]).tolist()
