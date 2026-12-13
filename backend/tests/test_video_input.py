"""Decoder/pipeline integration using a tiny randomly initialized model, not an accuracy test."""
import tempfile
import unittest
from pathlib import Path

class VideoInputTests(unittest.TestCase):
    def test_actual_video_decoder_and_pipeline_contract(self):
        import cv2
        import numpy as np
        import torch
        from transformers import VideoMAEConfig,VideoMAEForVideoClassification,VideoMAEImageProcessor,VideoClassificationPipeline
        from video_signals import temporal_signal
        torch.set_num_threads(2)
        config=VideoMAEConfig(image_size=16,patch_size=8,num_frames=4,tubelet_size=2,hidden_size=16,intermediate_size=32,num_hidden_layers=1,num_attention_heads=2,id2label={0:'deepfake',1:'real'},label2id={'deepfake':0,'real':1})
        model=VideoMAEForVideoClassification(config).eval()
        processor=VideoMAEImageProcessor(size={'shortest_edge':16},crop_size={'height':16,'width':16})
        pipe=VideoClassificationPipeline(model=model,image_processor=processor,device=-1)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'fixture.avi'
            writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),8,(16,16))
            self.assertTrue(writer.isOpened())
            try:
                for i in range(8):writer.write(np.full((16,16,3),i*24,dtype=np.uint8))
            finally:writer.release()
            result=pipe(str(path))
        score=temporal_signal(result)
        self.assertIsNotNone(score)
        self.assertGreaterEqual(score,0);self.assertLessEqual(score,1)
