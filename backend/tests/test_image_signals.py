import io
import unittest
from unittest.mock import Mock
from PIL import Image
from image_signals import image_signal


def fixture(size=(300, 400), animated=False):
    buf = io.BytesIO()
    img = Image.new('RGB', size)
    if animated:
        img.save(buf, 'GIF', save_all=True, append_images=[Image.new('RGB', size, 'red')])
    else:
        exif = Image.Exif()
        exif[274] = 6
        img.save(buf, 'JPEG', exif=exif)
    return buf.getvalue()


class ImageChecks(unittest.TestCase):
    def test_invalid_inputs_do_not_call_classifier(self):
        classifier = Mock()
        for raw in [b'', b'broken', fixture((32,32)), fixture(animated=True)]:
            self.assertIn('error', image_signal(raw, classifier, 'legacy'))
        classifier.assert_not_called()

    def test_reject_ambiguous_outputs(self):
        real = dict(label='Realism',score=.5)
        for rows in [[],[real],[real,real],[real,dict(label='LABEL_1',score=.5)],
                     [real,dict(label='Deepfake',score=.9)],[real,dict(label='Deepfake',score=float('nan'))]]:
            self.assertIn('error', image_signal(fixture(), Mock(return_value=rows), 'legacy'))

    def test_orientation_and_no_authenticity_claim(self):
        for p in (0.,.5,1.):
            classifier = Mock(return_value=[dict(label='Deepfake',score=p),dict(label='Realism',score=1-p)])
            r = image_signal(fixture(), classifier, 'legacy')
            self.assertEqual(classifier.call_args.args[0].size,(400,300))
            self.assertEqual(r['fake_prob'],p)
            self.assertEqual(r['verdict'],'Uncertain')
            self.assertNotIn('confidence',r)
