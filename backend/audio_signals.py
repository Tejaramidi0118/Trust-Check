"""Validate audio outputs without treating unknown labels or silence as genuine."""
import math


def audio_signal(predictions, model, music=False):
    fake = {'ai generated', 'fake', 'generated'} if music else {'fake', 'spoof'}
    real = {'human composed', 'human', 'real'} if music else {'real', 'bonafide', 'bona fide'}
    scores = {}
    if not isinstance(predictions, list):
        return {'error': 'Audio detector returned invalid output.'}
    for row in predictions:
        if not isinstance(row, dict) or not isinstance(row.get('label'), str):
            return {'error': 'Audio detector returned invalid labels.'}
        label = row['label'].strip().lower().replace('-', ' ').replace('_', ' ')
        value = row.get('score')
        if label not in fake | real or isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
            return {'error': 'Audio detector returned unknown labels or invalid scores.'}
        kind = 'fake' if label in fake else 'real'
        if kind in scores:
            return {'error': 'Audio detector returned duplicate class labels.'}
        scores[kind] = float(value)
    if set(scores) != {'fake', 'real'} or abs(sum(scores.values()) - 1) > .02:
        return {'error': 'Audio detector did not return a complete normalized binary result.'}
    return {'verdict': 'Uncertain', 'fake_prob': scores['fake'], 'model': model,
            'note': 'Experimental music signal; authenticity not assessed.' if music else
                    'Experimental speech signal; background noise can cause false positives. Authenticity not assessed.'}
