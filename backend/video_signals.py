"""Keep temporal, frame and speech signals separate; no authenticity fusion."""
import math


def valid_score(value):
    return (not isinstance(value, bool) and isinstance(value, (int, float))
            and math.isfinite(value) and 0 <= value <= 1)


def temporal_signal(predictions):
    if not isinstance(predictions, list) or not predictions:
        return None
    # Unknown labels must not silently become a zero fake score.
    fake_labels = {'fake', 'deepfake', 'manipulated'}
    real_labels = {'real', 'authentic', 'genuine'}
    scores = {}
    for row in predictions:
        if not isinstance(row, dict) or not isinstance(row.get('label'), str) or not valid_score(row.get('score')):
            return None
        label = row['label'].strip().lower()
        if label not in fake_labels | real_labels:
            return None
        kind = 'fake' if label in fake_labels else 'real'
        if kind in scores:
            return None
        scores[kind] = float(row['score'])
    if set(scores) != {'fake', 'real'} or abs(sum(scores.values()) - 1) > .02:
        return None
    return scores['fake']


def analyze_video_signals(path, video_pipe, frame_analysis, audio_analysis, model_name):
    details = {}
    score = None
    if video_pipe is not None:
        try:
            score = temporal_signal(video_pipe(path))
        except Exception:
            pass
    details['temporal'] = {'status': 'available' if score is not None else 'unavailable',
                           'model_score': score, 'model': model_name}
    for name, analyze in [('frames', frame_analysis), ('audio', audio_analysis)]:
        try:
            raw = analyze(path)
            value = raw.get('fake_prob') if isinstance(raw, dict) and not raw.get('error') else None
            details[name] = {'status': 'available' if valid_score(value) else 'unavailable',
                             'model_score': float(value) if valid_score(value) else None}
        except Exception:
            details[name] = {'status': 'unavailable', 'model_score': None}
    if score is None:
        return {'error': 'Temporal video detector unavailable or returned unrecognized labels. Frame or audio scores cannot establish video authenticity.', 'signals': details}
    return {'type': 'video', 'verdict': 'Uncertain', 'fake_prob': score,
            'model': model_name, 'signals': details,
            'note': 'Unvalidated temporal model signal. Frame and audio scores are separate; no face localization, lip-sync verification or authenticity conclusion was performed.'}
