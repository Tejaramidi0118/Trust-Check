"""Translate experimental model output without claiming authenticity."""
import math

LIMITATION = "Experimental model signal only. It may misclassify real or generated media and cannot establish authenticity."


def screening_result(result, media_type):
    if not isinstance(result, dict) or result.get('error'):
        raise ValueError('The detector did not produce a usable result.')
    score = result.get('fake_prob')
    if isinstance(score, bool) or not isinstance(score, (float, int)) or not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError('The detector did not produce a valid model score.')
    output = {
        'verdict': 'Uncertain',
        'mode': 'experimental',
        'media_type': media_type,
        'model_score': float(score),
        'model': result.get('model', 'Legacy experimental detector'),
        'reasoning': LIMITATION,
        'limitations': [LIMITATION, 'No spatial heatmap, face boundary, lighting, lip-sync, or metadata authenticity test was performed.'],
    }

    if media_type == 'video' and isinstance(result.get('signals'), dict):
        output['signals'] = {
            name: {'status': signal.get('status'), 'model_score': signal.get('model_score')}
            for name, signal in result['signals'].items()
            if name in {'temporal', 'frames', 'audio'} and isinstance(signal, dict)
            and signal.get('status') in {'available', 'unavailable'}
            and (signal.get('model_score') is None or
                 (not isinstance(signal.get('model_score'), bool)
                  and isinstance(signal.get('model_score'), (int, float))
                  and math.isfinite(signal['model_score']) and 0 <= signal['model_score'] <= 1))
        }
        output['limitations'].append('Temporal, frame and audio scores are separate unvalidated signals, not a combined probability of manipulation.')
    return output
