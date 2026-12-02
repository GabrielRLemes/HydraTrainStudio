# Third-party components

The MIT license at the repository root covers HydraTrainStudio's original code. The installer downloads components and models from their own projects; each download keeps its own license and terms of use.

## Software

| Component | Used for | Source |
|---|---|---|
| lora-scripts-anima, with sd-scripts and musubi-tuner | Training | [amenorira/lora-scripts-anima](https://github.com/amenorira/lora-scripts-anima) |
| ComfyUI | Test images | [comfyanonymous/ComfyUI](https://github.com/comfyanonymous/ComfyUI) |
| llama.cpp | Local vision server | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) |
| uv | Python and environment installation | [astral-sh/uv](https://github.com/astral-sh/uv) |
| PyTorch | Training and test environments | [pytorch.org](https://pytorch.org) |
| Pillow, PyAV, NumPy, Requests, psutil, nvidia-ml-py, PyYAML | Desktop interface | Installed from PyPI |

The training engine and ComfyUI revisions, with their SHA-256 digests, are pinned in [app/engine_lock.py](app/engine_lock.py).

## Models

| Model | Used for | Source |
|---|---|---|
| Krea 2 Raw and Turbo, Qwen3-VL 4B text encoder, Qwen Image VAE | Krea 2 training and tests | [Comfy-Org/Krea-2](https://huggingface.co/Comfy-Org/Krea-2) |
| Anima Base v1.0 and Qwen3 0.6B text encoder | Anima training and tests | [circlestone-labs/Anima](https://huggingface.co/circlestone-labs/Anima) |
| Illustrious XL v0.1 | Illustrious training and tests | [OnomaAIResearch/Illustrious-xl-early-release-v0](https://huggingface.co/OnomaAIResearch/Illustrious-xl-early-release-v0) |
| Qwen3-VL 8B Instruct (abliterated, GGUF) | Default caption model | [mradermacher/Qwen3-VL-8B-Instruct-abliterated-v1-GGUF](https://huggingface.co/mradermacher/Qwen3-VL-8B-Instruct-abliterated-v1-GGUF) |
| JoyCaption Beta One (optional) | Caption model | [Original model card](https://huggingface.co/fancyfeast/llama-joycaption-beta-one-hf-llava) · [GGUF conversion](https://huggingface.co/cinnabrad/llama-joycaption-beta-one-hf-llava-mmproj-gguf) |
| Tokenizer files | Training text encoders | [Qwen/Qwen3-VL-4B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) · [openai/clip-vit-large-patch14](https://huggingface.co/openai/clip-vit-large-patch14) · [laion/CLIP-ViT-bigG-14-laion2B-39B-b160k](https://huggingface.co/laion/CLIP-ViT-bigG-14-laion2B-39B-b160k) |

Revisions, URLs and hashes of the default weights are listed in [app/arquivos.json](app/arquivos.json). Weights are downloaded only for the components you select. Custom models follow the terms of the repository you choose.
