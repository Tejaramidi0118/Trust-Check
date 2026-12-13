"""ZeroGPU entry point. Local checks use a separate harness."""

import spaces
from engine import Detector
from ui import build

models = Detector("cuda")


@spaces.GPU(duration=10)
def image_gpu(data):
    return models.image(data)


@spaces.GPU(duration=30)
def video_gpu(data):
    return models.video(data)


if __name__ == "__main__":
    build(image_gpu, video_gpu).launch(
        share=False, max_file_size="50mb", show_error=False
    )
