"""Input checks and explicit labels for the legacy Realism/Deepfake classifier."""
import io
import math
from PIL import Image, ImageOps


def image_signal(raw, classifier, model_name):
    if classifier is None:
        return {'error': 'Image model unavailable.'}
    try:
        with Image.open(io.BytesIO(raw)) as image:
            if image.width * image.height > 24_000_000 or min(image.size) < 224:
                return {'error': 'Image resolution is outside the screening range.'}
            if getattr(image, 'n_frames', 1) != 1:
                return {'error': 'Animated or multi-frame images are unsupported.'}
            rgb = ImageOps.exif_transpose(image).convert('RGB')
        predictions = classifier(rgb, top_k=2)
        scores = {}
        for prediction in predictions:
            label, score = prediction['label'], prediction['score']
            if (label not in ('Realism', 'Deepfake') or label in scores
                    or type(score) not in (float, int) or not math.isfinite(score)
                    or not 0 <= score <= 1):
                raise ValueError
            scores[label] = score
        if len(scores) != 2 or abs(sum(scores.values()) - 1) > .001:
            raise ValueError
        return {'type': 'image', 'model': model_name, 'verdict': 'Uncertain',
                'fake_prob': scores['Deepfake'],
                'note': 'Experimental classifier output. Image authenticity remains unresolved.'}
    except Exception:
        return {'error': 'Image decoding or classification failed. No conclusion was made.'}
