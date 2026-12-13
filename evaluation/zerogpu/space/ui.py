import gradio as gr
from engine import image_input, video_input


def build(image_gpu, video_gpu):
    def screen_image(path):
        try:
            data = image_input(path)
        except Exception:
            raise gr.Error(
                "Choose a readable still image up to 40 MP and 50 MB."
            ) from None
        return image_gpu(data)

    def screen_video(path):
        try:
            data = video_input(path)
        except Exception:
            raise gr.Error(
                "Choose a readable MP4, 1–60 seconds, at least 16 frames, up to 4K and 50 MB."
            ) from None
        return video_gpu(data)

    with gr.Blocks(delete_cache=(300, 600), analytics_enabled=False) as demo:
        gr.Markdown(
            "# TrustCheck AI · Experimental screening\nUse non-sensitive test files only. Files are transferred on selection. Results can be wrong, especially on edited or compressed media."
        )
        for name, types, fn in [
            ("image", [".jpg", ".jpeg", ".png", ".webp", ".avif"], screen_image),
            ("video", [".mp4"], screen_video),
        ]:
            with gr.Tab(name.title()):
                file = gr.File(
                    label="Select a test " + name, file_types=types, type="filepath"
                )
                if name == "video":
                    gr.Markdown(
                        "Only 16 frames are sampled. Short AI segments can be missed."
                    )
                result = gr.JSON(label="Screening result")
                file.change(lambda: None, outputs=result, queue=False, api_visibility="private")
                gr.Button("Screen " + name).click(
                    fn,
                    file,
                    result,
                    api_name="screen_" + name,
                    concurrency_id="detectors",
                    concurrency_limit=1,
                )
    return demo.queue(max_size=4, api_open=False)
