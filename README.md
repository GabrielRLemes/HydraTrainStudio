<div align="center">
  <img src="HydraTrainStudio_Assets/branding/hydra_lockup_compact.png" width="420" alt="HydraTrainStudio">
  <p><strong>Collect media. Review your dataset. Train and compare your LoRAs.</strong></p>
  <p>A guided local workflow for Krea 2, Anima and Illustrious.</p>
  <p><a href="https://github.com/GabrielRLemes/HydraTrainStudio/releases"><b>Download for Windows or Linux</b></a> · <a href="#installation">Installation</a> · <a href="#your-first-project">Getting started</a> · <a href="#upcoming-updates">Upcoming updates</a></p>
</div>

![HydraTrainStudio home screen](docs/inicio.png)

HydraTrainStudio is a desktop app that takes images from a download or a local folder to an approved training set, trains a LoRA and helps you compare the resulting checkpoints. Every step runs in one application on your own NVIDIA GPU.

**Search, download or import → Extract video frames → Review crops, tags and captions → Approve → Train → Compare checkpoints**

The app integrates established engines: sd-scripts and musubi-tuner (through [lora-scripts-anima](https://github.com/amenorira/lora-scripts-anima)) for training, ComfyUI for test images and llama.cpp for local vision. See [Third-party components](THIRD_PARTY.md).

> **Preview software.** Releases are tagged `v0.1.0-preview.N`. Installation and startup are tested automatically on Windows and Ubuntu; GPU training is validated manually on Windows. See [Known limitations](#known-limitations).

## Features

### Media
- **Search and download** from e621, Danbooru, Gelbooru, Derpibooru and Rule34.xxx, with included and excluded tags and a per-site limit (plus a minimum score on e621). Some sites require an account or API key, entered in Settings → Sources and accounts. You are responsible for having the right to use what you download; the app asks you to confirm this before each download.
- **Import local images and videos**, a folder with adjacent TXT captions, or an existing project, database or manifest.
- **Extract video frames** while skipping near-identical frames and limiting frames per scene and per video.
- **Detect duplicates** inside a project, and across projects with the optional shared index.

### Review and captions
- Review thumbnails with Ctrl/Shift multiple selection, adjust the square crop on the image and edit tags and captions.
- Generate tags and captions with a vision model, improve an existing caption while keeping your wording, or regenerate them for a selection or the whole project. Manual edits are protected, and replaced text is kept in each item's history.
- **Region-assisted captions:** paint and label a region to guide the vision model, then confirm which notes enter the training caption.
- **Caption prompts:** create, copy and rename named prompts, and choose a vision model per prompt.
- Approve each image at the calibrated resolution. The approved PNG and caption are frozen by hash; changing the crop or caption requires a new approval.

### Training
- **Calibration:** a short probe measures VRAM and RAM on your computer and selects the largest resolution that fits the chosen preset (Ideal, Recommended or Experimental).
- **Automatic** settings, or **Advanced** control of epochs, rank, alpha, batch size, gradient accumulation, optimizer, learning-rate schedule, warmup, gradient clipping, seed and save precision.
- Checkpoints are saved at regular intervals in `dados/loras`.

### Testing and comparison
- Generate checkpoint grids with shared prompts and seeds in a private ComfyUI process, mark favorites, retest with another seed and resume an incomplete grid.
- **Blind ranking:** compare anonymous images over ten shared-seed rounds, award 5, 3 and 1 points to your top three and reveal the checkpoints at the end.
- Use the family's default test model or select a compatible file. Each comparison records its test model for later resumes and retests.

### Other tools
- **LoRA merging:** combine two or more classic LoRAs of the same family, each with its own weight. The factors are concatenated, so the merged file is larger than its inputs.
- **Project backup** to a ZIP file.
- **Interface:** light and dark themes, adjustable font size, and Portuguese, English, Spanish and Simplified Chinese (translation coverage is partial).

## Requirements

| | |
|---|---|
| **GPU** | NVIDIA with CUDA, required for training and local vision. Development used an RTX 3060 Laptop GPU with 12 GB of VRAM and 32 GB of RAM. |
| **Windows** | Windows x64. Setup installs for your account and does not need administrator rights. |
| **Linux** (experimental) | x86-64 with a graphical desktop, an NVIDIA driver compatible with CUDA 13, Python 3.11+ with Tk and venv, curl and unzip. Building llama.cpp needs CMake, a C++ compiler and nvcc; an existing `llama-server` on PATH also works. Saved credentials use the desktop's Secret Service keyring. |
| **Disk** | See [Download sizes](#download-sizes). Each training engine or ComfyUI environment adds about 3–6 GB, and training runs keep caches in `dados/treinos`. |

Resolution limits depend on your hardware, so calibrate on the computer you will train with. For reference, on the 12 GB RTX 3060 above:

| Profile | Ideal | Recommended | Experimental |
|---|---:|---:|---:|
| Krea 2 | 512 px | 640 px | 768 px |
| Anima | 768 px | 896 px | 1024 px |
| Illustrious | 768 px | 896 px | 1024 px |

## Installation

### Windows
1. Download **HydraTrainStudio-Windows.exe** from the [latest release](https://github.com/GabrielRLemes/HydraTrainStudio/releases).
2. Run it and follow the setup wizard: choose the folder (by default `%LOCALAPPDATA%\HydraTrainStudio`), the training families, caption models, test models and shortcuts.
3. Choose **Finish** to open the app. Later, open it from your shortcut or from `HydraTrainStudio.exe` in the installation folder.

The installer and launcher are not yet code-signed, so Windows SmartScreen may show a warning. You can compare the downloaded files with `SHA256SUMS` in the same release. The installer also verifies the application package's SHA-256 checksum before extracting it.

### Linux (experimental)
Download **HydraTrainStudio-Linux.sh** and run `bash HydraTrainStudio-Linux.sh` from a graphical session. The wizard offers the same choices as on Windows. Open the app again from your launcher or with `bash abrir-linux.sh` in the installation folder.

### Add components later
Leave training and caption selections empty for a Studio-only installation. To add components later, use **Settings → Components → Install components…**. Existing training engines, ComfyUI installations and vision executables can be selected in **Settings → Components**.

### Update
Close the app, run the new release's installer and choose the same folder. The application files are replaced; your projects, settings, LoRAs and downloaded components in `dados` and `componentes` are kept.

### Uninstall
There is no uninstaller yet. Delete the installation folder and the shortcuts you created. Back up `dados` first if you want to keep your projects and LoRAs.

## Your first project

1. In **Settings → Project and preset**, choose the model family and preset, then calibrate. In **AI and prompts**, set up the vision service.
2. In **Media**, search and download, import files or extract video frames.
3. In **Review**, adjust crops and edit tags and captions, using AI actions on a selection or across the project. Approve the images for training.
4. In **Training and testing**, keep **Automatic** or open **Advanced**, then start training.
5. In **Test and compare**, generate a grid or a blind ranking with the checkpoints of the new run.

Krea 2 uses natural-language captions; Anima and Illustrious use tags.

## Models and services

### Training families
| Family | Training base | Default test model |
|---|---|---|
| Krea 2 | Krea 2 Raw (int8) | Krea 2 Turbo (int8) |
| Anima | Anima Base v1.0 | Anima Base v1.0 |
| Illustrious | Illustrious XL v0.1 | Illustrious XL v0.1 |

Each family uses fixed model files. The installer verifies the downloaded weights against the hashes in [app/arquivos.json](app/arquivos.json), and a local copy must match the same hash.

### Vision services
| Service | Notes |
|---|---|
| llama.cpp, managed by the app | Default. Qwen3-VL 8B or JoyCaption Beta One, or any local GGUF model with its matching projector. An optional reasoning (Think) mode can use a separate GGUF model for every vision request. |
| llama.cpp or Ollama already running | Local addresses are used directly. An address on another computer must use HTTPS and is confirmed before images are sent. |
| Google Gemini, OpenRouter | Require an API key. The app asks for confirmation before sending images. |

Saved accounts and API keys are encrypted with Windows DPAPI, or stored in the Secret Service keyring on Linux.

### Download sizes
| Selection | Approximate download |
|---|---:|
| Krea 2 (Raw, Turbo test model, text encoder and VAE) | 36 GB |
| Anima (base, text encoder and VAE) | 5.6 GB |
| Illustrious XL v0.1 | 6.9 GB |
| Qwen3-VL 8B captions (model, projector and llama.cpp for Windows) | 8.2 GB |
| JoyCaption Beta One (model and projector) | 5.8 GB |

Custom models chosen by URL or from your computer are not included in these figures.

## Known limitations

- Training images are square crops at the calibrated resolution; aspect-ratio buckets are not supported.
- Automated checks cover installation, startup and security regressions, not GPU training. Full Linux GPU installation and training remain to be validated.
- Windows binaries are not code-signed.
- Translation coverage is partial; some messages appear only in Portuguese.

## Upcoming updates

These are roadmap items, with release dates to be announced.

| Planned feature | What it will help you do |
|---|---|
| **Expanded checkpoint comparator** | Inspect two checkpoints side by side with synchronized zoom, switch between seeds and compare LoRA strengths. |
| **More complete batch tag editor** | Find and replace tags, remove tags across a selection, standardize terms and undo batch edits. |
| **Goal-based preparation** | Choose a training goal such as style, character, object or clothing, then receive captioning guidance and suggested tests tailored to that goal. |
| **More search and download sources** | Collect media from additional supported sites through the existing search, download and review workflow. |

We also plan to validate clean installations on Windows and Linux GPUs, expand test-model compatibility information and complete translation coverage.

## Feedback and contributing

[Open an issue](https://github.com/GabrielRLemes/HydraTrainStudio/issues) with the release version, your operating system and GPU, the model family and the step where the problem occurred. Logs are in `dados/logs`; the Windows installer log is `%TEMP%\HydraTrainStudio-install.log`. Remove API keys and personal paths before attaching logs. Feature suggestions and reports from real training projects are welcome.

Release notes are in [release/NOTAS.md](release/NOTAS.md) and on the [Releases page](https://github.com/GabrielRLemes/HydraTrainStudio/releases). Build instructions, in Portuguese, are in [docs/PUBLICAR.md](docs/PUBLICAR.md).

## License

Original code is released under the [MIT license](LICENSE). Models and training engines are downloaded from their own projects and keep their own terms; see [Third-party components](THIRD_PARTY.md).
