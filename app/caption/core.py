"""Vision requests, caption metadata, dataset image rendering and atomic writes.
No executable code is downloaded from image providers.
"""
from __future__ import annotations

import base64
import io
import json
import re
from dataclasses import dataclass
from pathlib import Path

import requests
from net_limits import NoRedirectSession, response_json
from PIL import Image, ImageOps


# ---------- Caption v4 helpers ----------

NSFW_HINT_TAGS = {
    'nude', 'naked', 'nipples', 'breasts', 'big_breasts', 'small_breasts', 'areola', 'navel', 'penis', 'balls',
    'vagina', 'vulva', 'pussy', 'clitoris', 'ass', 'anus', 'butt', 'buttocks', 'spread_legs', 'cameltoe',
    'underwear', 'panties', 'bra', 'lingerie', 'thong', 'topless', 'bottomless', 'partially_clothed',
    'fully_nude', 'completely_nude', 'erection', 'sex', 'cum', 'cumshot', 'cum_in_pussy', 'cum_in_ass',
    'cum_on_body', 'cum_on_face', 'cumdrip', 'fellatio', 'cunnilingus', 'oral', 'deepthroat', 'anal',
    'vaginal_penetration', 'anal_penetration', 'double_penetration', 'fingering', 'handjob', 'footjob',
    'scissoring', 'tribadism', 'masturbation', 'dildo', 'vibrator', 'sex_toy', 'gag', 'bondage', 'bdsm',
    'rape', 'forced', 'presenting', 'spread_pussy', 'spreading', 'penetration', 'genital_focus', 'breast_focus',
    'pov', 'sex_from_behind', 'missionary_position', 'doggystyle', 'cowgirl_position', 'reverse_cowgirl_position',
}

ANATOMY_HINTS = {
    'breasts', 'big_breasts', 'small_breasts', 'flat_chest', 'wide_hips', 'thick_thighs', 'slim', 'muscular',
    'curvy', 'hourglass_figure', 'waist', 'abs', 'penis', 'balls', 'vagina', 'vulva', 'pussy', 'anus', 'tail',
    'wings', 'horns', 'claws', 'fangs', 'anthro', 'feral', 'humanoid', 'genitals', 'nipples', 'navel'
}
CLOTHING_HINTS = {
    'dress', 'skirt', 'shirt', 'jacket', 'hoodie', 'coat', 'cape', 'gloves', 'stockings', 'pantyhose', 'socks',
    'boots', 'shoes', 'heels', 'sandals', 'hat', 'cap', 'scarf', 'armor', 'uniform', 'bikini', 'swimsuit',
    'underwear', 'lingerie', 'bra', 'panties', 'thong', 'leotard', 'bodysuit', 'apron', 'kimono', 'robe'
}
POSE_HINTS = {
    'solo', 'duo', 'group', 'looking_at_viewer', 'looking_back', 'standing', 'sitting', 'kneeling', 'lying',
    'crouching', 'sprawled', 'bent_over', 'from_behind', 'from_above', 'from_below', 'close-up', 'upper_body',
    'full_body', 'portrait', 'selfie', 'pov', 'spread_legs', 'legs_up', 'presenting', 'facing_viewer', 'profile'
}
BACKGROUND_HINTS = {
    'indoors', 'outdoors', 'bedroom', 'bed', 'bathroom', 'shower', 'forest', 'park', 'beach', 'ocean', 'street',
    'city', 'room', 'sofa', 'couch', 'window', 'night', 'day', 'sunset', 'sky', 'grass', 'water', 'table'
}
META_SKIP = {'hi_res', 'highres', 'absurd_res', 'signature', 'watermark', 'tagme', 'source_request', 'translation_request'}


def _pretty_tags(values: list[str], limit: int | None = None) -> str:
    seen, out = set(), []
    for tag in values:
        if not isinstance(tag, str):
            continue
        tag = tag.strip()
        if not tag or tag in seen:
            continue
        seen.add(tag)
        out.append(tag.replace('_', ' '))
        if limit and len(out) >= limit:
            break
    return ', '.join(out)


def infer_nsfw(tags: list[str], rating: str = '') -> bool:
    if (rating or '').lower() in {'q', 'e'}:
        return True
    stags = {str(t).lower() for t in tags}
    return any(t in NSFW_HINT_TAGS for t in stags)


def split_general_tags(tags: list[str]) -> dict[str, list[str]]:
    buckets = {
        'anatomy': [], 'clothing': [], 'pose_action': [], 'nsfw': [], 'background': [], 'other': []
    }
    for raw in tags:
        t = str(raw).lower().strip()
        if not t or t in META_SKIP:
            continue
        if t in NSFW_HINT_TAGS:
            buckets['nsfw'].append(t)
        elif t in ANATOMY_HINTS or 'breast' in t or 'thigh' in t or 'hip' in t or 'nipple' in t:
            buckets['anatomy'].append(t)
        elif t in CLOTHING_HINTS:
            buckets['clothing'].append(t)
        elif t in POSE_HINTS or 'pose' in t or 'looking' in t:
            buckets['pose_action'].append(t)
        elif t in BACKGROUND_HINTS:
            buckets['background'].append(t)
        else:
            buckets['other'].append(t)
    return buckets


def normalize_tag_groups(tag_groups: dict | None) -> dict[str, list[str]]:
    base = {k: [] for k in ('artist', 'copyright', 'character', 'species', 'general', 'lore', 'meta', 'contributor', 'invalid')}
    if isinstance(tag_groups, dict):
        for k, vals in tag_groups.items():
            if isinstance(vals, list):
                base[k] = [str(v) for v in vals if isinstance(v, str)]
    return base


def build_structured_metadata(tags: list[str], rating: str = '', tag_groups: dict | None = None) -> str:
    groups = normalize_tag_groups(tag_groups)
    if not any(groups.values()):
        groups['general'] = [str(t) for t in tags if isinstance(t, str)]
    general_split = split_general_tags(groups.get('general', []) or [])
    nsfw = infer_nsfw(tags, rating)
    lines = []
    rating_label = {'s': 'safe', 'q': 'questionable', 'e': 'explicit'}.get((rating or '').lower(), rating or 'unknown')
    lines.append(f'Rating: {rating_label}.')
    if groups['character']:
        lines.append('Character identities: ' + _pretty_tags(groups['character'], 18) + '.')
    if groups['species']:
        lines.append('Species or creature types: ' + _pretty_tags(groups['species'], 18) + '.')
    if groups['copyright']:
        lines.append('Series or franchise context: ' + _pretty_tags(groups['copyright'], 12) + '.')
    if general_split['anatomy']:
        lines.append('Visible body/anatomy clues: ' + _pretty_tags(general_split['anatomy'], 22) + '.')
    if general_split['clothing']:
        lines.append('Clothing or accessories: ' + _pretty_tags(general_split['clothing'], 22) + '.')
    if general_split['pose_action']:
        lines.append('Pose, action, framing or gaze: ' + _pretty_tags(general_split['pose_action'], 26) + '.')
    if general_split['background']:
        lines.append('Background or setting clues: ' + _pretty_tags(general_split['background'], 20) + '.')
    if nsfw:
        nsfw_tags = list(general_split['nsfw'])
        extras = [t for t in general_split['other'] if any(k in t for k in ('sex', 'cum', 'nude', 'undress', 'arousal', 'genital', 'penetr', 'oral', 'anal', 'kiss', 'lick', 'moan', 'spread', 'pussy', 'penis', 'breast', 'ass'))]
        for t in extras:
            if t not in nsfw_tags:
                nsfw_tags.append(t)
        if nsfw_tags:
            lines.append('NSFW or sexual-content clues: ' + _pretty_tags(nsfw_tags, 32) + '.')
        lines.append('Instruction: if the scene is sexual or explicit, describe the explicit content clearly and concretely, including visible anatomy, participant count, interaction type, exposure, positioning, penetration/oral/manual contact, toys, and fluids when supported by the image or metadata.')
    leftovers = [t for t in general_split['other'] if t not in general_split['nsfw']]
    if leftovers:
        lines.append('Other relevant tags: ' + _pretty_tags(leftovers, 30) + '.')
    return '\n'.join(lines)


def atomic_text(path: Path, value: str) -> None:
    import tempfile
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf8", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(value.rstrip() + "\n")
        temp.replace(path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def atomic_json(path: Path, obj: dict) -> None:
    atomic_text(path, json.dumps(obj, ensure_ascii=False, indent=2))


def opaque_rgb(image: Image.Image) -> Image.Image:
    """Flatten transparency on neutral gray, not undefined RGB in clear pixels."""
    image = image.copy()
    if image.mode in ('RGBA', 'LA') or (image.mode == 'P' and 'transparency' in image.info):
        foreground = image.convert('RGBA')
        background = Image.new('RGBA', image.size, (128, 128, 128, 255))
        return Image.alpha_composite(background, foreground).convert('RGB')
    return image.convert('RGB')


def input_jpeg_bytes(image_path: Path, max_side: int = 1152) -> str:
    """Convert to a small JPEG for multimodal APIs; original untouched."""
    with Image.open(image_path) as source:
        if getattr(source, 'is_animated', False):
            source.seek(0)
        img = opaque_rgb(ImageOps.exif_transpose(source))
        img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, 'JPEG', quality=88, optimize=True)
    return base64.b64encode(buf.getvalue()).decode('ascii')


@dataclass
class AIConfig:
    provider: str
    model: str
    key: str
    prompt: str
    trigger: str
    ollama_url: str = 'http://127.0.0.1:11434'
    llama_url: str = 'http://127.0.0.1:8080'
    max_tokens: int = 550
    thinking: bool = False
    approved_endpoint: str = ''


def inference_base(url):
    import ipaddress
    from urllib.parse import urlsplit, urlunsplit
    raw = url.strip()
    if any(ord(c) < 32 or c == chr(92) for c in raw):
        raise ValueError("Endereço de IA inválido.")
    p = urlsplit(raw)
    if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None or p.query or p.fragment:
        raise ValueError("Endereço de IA inválido.")
    host = p.hostname.lower()
    if "%" in host:
        raise ValueError("Endereço de IA inválido.")
    if host == "localhost":
        host = "127.0.0.1"
    try:
        local = ipaddress.ip_address(host).is_loopback
    except ValueError:
        local = False
    if not local and p.scheme != "https":
        raise ValueError("Servidor de IA externo exige HTTPS.")
    authority = f"[{host}]" if ":" in host else host
    if p.port is not None:
        authority += f":{p.port}"
    return urlunsplit((p.scheme, authority, p.path.rstrip("/"), "", "")), local


def llama_server_base(url):
    base, _ = inference_base(url)
    for suffix in ("/v1/chat/completions", "/v1/models", "/v1/health", "/health", "/v1"):
        if base.endswith(suffix):
            return base[:-len(suffix)]
    return base


def confirm_inference_endpoint(cfg, ask):
    if cfg.provider not in ("Ollama (local)", "llama.cpp (local)"):
        return
    url = cfg.ollama_url if cfg.provider == "Ollama (local)" else cfg.llama_url
    base, local = inference_base(url)
    if not local:
        if not ask("Provedor externo", f"Enviar imagens, prompts e anotações desta operação para {base}?"):
            raise ValueError("Envio cancelado.")
        cfg.approved_endpoint = base


def inference_json(method, url, *, loopback=False, **kwargs):
    with NoRedirectSession() as session:
        if loopback:
            session.trust_env = False
        with session.request(method, url, stream=True, allow_redirects=False, **kwargs) as resp:
            if 300 <= resp.status_code < 400:
                raise ValueError("Redirecionamento de IA recusado.")
            resp.raise_for_status()
            return response_json(resp)


def authorized_base(url, approved_endpoint):
    base, local = inference_base(url)
    if not local and base != approved_endpoint:
        raise ValueError("Confirme o endereço externo antes do envio.")
    return base, local


def llama_multimodal_payload(model: str, prompt: str, b64: str,
                             *, max_tokens: int = 400, thinking: bool = False) -> dict:
    """OpenAI chat format supported by llama-server running Qwen3-VL with --mmproj."""
    payload = {
        'model': model.strip(),
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': prompt},
            {'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + b64}},
        ]}],
        'stream': False,
        'temperature': 0.2,
        'max_tokens': max_tokens,
    }
    if thinking:
        payload.update(chat_template_kwargs={"enable_thinking":True},reasoning_format="deepseek",
                       max_tokens=max_tokens+768)
    return payload


def llama_chat(base_url: str, payload: dict, *, timeout: int = 360, approved_endpoint='') -> str:
    try:
        base, local = authorized_base(base_url, approved_endpoint)
        obj = inference_json("POST", llama_server_base(base) + "/v1/chat/completions", loopback=local,
                             json=payload, timeout=(10, timeout))
        choices = obj.get('choices') or []
        if not choices:
            raise ValueError('O llama.cpp não retornou choices. Confira o console do servidor.')
        msg = choices[0].get('message') or {}
        text = msg.get('content', '')
        if isinstance(text, list):
            text = ' '.join(p.get('text', '') for p in text if isinstance(p, dict))
        text = str(text or '').strip()
        if payload.get("chat_template_kwargs",{}).get("enable_thinking"):
            parsed=re.search(r"<think>.*?</think>",text,flags=re.S|re.I)
            if not parsed and not str(msg.get("reasoning_content") or msg.get("reasoning") or "").strip():
                raise ValueError("O servidor não retornou raciocínio separado. Confira o modelo Think ou desative a opção em IA e prompts.")
            text=re.sub(r"<think>.*?</think>","",text,flags=re.S|re.I).strip()
            if "<think>" in text.lower() or choices[0].get("finish_reason")=="length":
                raise ValueError("Resposta Think incompleta. A legenda anterior foi preservada.")
        if not text:
            finish = choices[0].get('finish_reason', '')
            reason = ' (a resposta consumiu tokens apenas no raciocínio)' if msg.get('reasoning_content') else ''
            raise ValueError(f'O llama.cpp retornou resposta final vazia (finish_reason={finish}){reason}. '
                             'Tente aumentar max_tokens, reduzir o prompt ou desativar thinking no modelo.')
        return text
    except requests.ConnectionError as exc:
        raise RuntimeError('Não foi possível conectar ao llama.cpp. Confira se o servidor está em execução '
                           'e se o endereço em Configurações → IA e prompts está correto.') from exc
    except requests.Timeout as exc:
        raise RuntimeError('O llama.cpp demorou demais para responder; confira o console e o uso de VRAM.') from exc
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else '?'
        raise RuntimeError(f'Erro HTTP {status} no llama.cpp.') from exc
    except (ValueError, requests.exceptions.JSONDecodeError) as exc:
        raise RuntimeError(f'Resposta inválida do llama.cpp: {exc}') from exc


def test_llama_vision(cfg: AIConfig) -> str:
    """Health check + synthetic image inference; avoids uploading user images in a test."""
    endpoint, local = authorized_base(cfg.llama_url, cfg.approved_endpoint)
    base = llama_server_base(endpoint)
    if not cfg.model.strip():
        raise ValueError('Informe o nome (alias) do modelo configurado no servidor llama.cpp.')
    try:
        inference_json("GET", base + "/health", loopback=local, timeout=(5, 15))
        models = inference_json("GET", base + "/v1/models", loopback=local, timeout=(5, 15))
        model_list = models.get("data") or []
    except requests.ConnectionError as exc:
        raise RuntimeError('Servidor llama.cpp offline. Inicie o servidor ou confira o endereço em Configurações → IA e prompts.') from exc
    except requests.Timeout as exc:
        raise RuntimeError('Tempo esgotado consultando o llama.cpp.') from exc
    except requests.HTTPError as exc:
        raise RuntimeError(f'Erro HTTP ao verificar llama.cpp: {exc}') from exc

    available = [str(x.get('id', '')) for x in model_list if isinstance(x, dict)]
    if available and cfg.model.strip() not in available:
        raise ValueError(f'Alias configurado: {cfg.model}. Modelos que o servidor informa: {", ".join(available)}. '
                         'Ajuste o campo Modelo para corresponder ao --alias do servidor.')
    chosen = next((x for x in model_list if x.get('id') == cfg.model.strip()), {})
    modalities = (chosen.get('architecture') or {}).get('input_modalities') if isinstance(chosen, dict) else None
    if isinstance(modalities, list) and 'image' not in modalities:
        raise ValueError('O modelo carregado não anuncia capacidade de receber imagens. '
                         'Verifique o projetor (--mmproj) do servidor.')

    # Two strong colors, visually distinct. A textual reply alone doesn't prove
    # accuracy; the answer is surfaced for manual inspection.
    with io.BytesIO() as buf:
        with Image.new('RGB', (224, 224), (238, 23, 35)) as sample:
            sample.save(buf, format='JPEG', quality=92)
        b64 = base64.b64encode(buf.getvalue()).decode('ascii')
    reply = llama_chat(endpoint, llama_multimodal_payload(
        cfg.model, 'Look at the attached image. What is its main color? Respond with one English color word.',
        b64, max_tokens=80, thinking=cfg.thinking), timeout=180, approved_endpoint=cfg.approved_endpoint)
    return (f'Servidor online: {base}\n'
            f'Modelo informado: {cfg.model}\n'
            f'Projetor multimodal: {"anunciado" if isinstance(modalities, list) else "não informado pela API"}\n'
            f'Imagem de teste: quadrado VERMELHO\n'
            f'Resposta da IA: {reply[:260]}\n\n'
            'O teste de visão foi concluído. Confira se o modelo reconheceu a cor vermelha.')


def describe_image(image_path: Path, tags: list[str], cfg: AIConfig,
                   rating: str = '', tag_groups: dict | None = None, *, include_metadata: bool = True) -> str:
    if cfg.provider == 'Nenhuma':
        return ''
    if not cfg.model.strip():
        raise ValueError('Informe o nome do modelo multimodal.')
    trigger = cfg.trigger.strip()
    prompt = cfg.prompt.replace('{trigger}', trigger)
    if include_metadata:
        structured = build_structured_metadata(tags, rating, tag_groups)
        prompt += '\n\nStructured image metadata (verify against the image and resolve contradictions):\n' + structured
        if tag_groups and isinstance(tag_groups, dict):
            raw_general = tag_groups.get('general') or []
            if raw_general:
                prompt += '\n\nRaw general tags: ' + ', '.join(map(str, raw_general[:180]))
        else:
            prompt += '\n\nRaw tags: ' + ', '.join(tags[:220])
    b64 = input_jpeg_bytes(image_path)
    if cfg.provider == 'llama.cpp (local)':
        payload=llama_multimodal_payload(cfg.model,prompt,b64,max_tokens=cfg.max_tokens,thinking=cfg.thinking)
        text=llama_chat(cfg.llama_url,payload,approved_endpoint=cfg.approved_endpoint)
    elif cfg.provider == 'Ollama (local)':
        base, local = authorized_base(cfg.ollama_url, cfg.approved_endpoint)
        obj = inference_json('POST', base + '/api/chat', loopback=local, json={
            'model': cfg.model.strip(),
            'messages': [{'role': 'user', 'content': prompt, 'images': [b64]}],
            'stream': False,
            'options': {'temperature': 0.2, 'num_predict': cfg.max_tokens},
        }, timeout=(15, 420))
        text = (obj.get('message') or {}).get('content', '')
    elif cfg.provider == 'Google Gemini':
        if not cfg.key:
            raise ValueError('Informe a API key do Google AI Studio.')
        url = ('https://generativelanguage.googleapis.com/v1beta/models/'
               + cfg.model.strip() + ':generateContent')
        obj = inference_json('POST', url, headers={'x-goog-api-key': cfg.key}, json={
            'contents': [{'parts': [
                {'text': prompt},
                {'inline_data': {'mime_type': 'image/jpeg', 'data': b64}},
            ]}],
            'generationConfig': {'temperature': 0.2, 'maxOutputTokens': cfg.max_tokens},
        }, timeout=(15, 180))
        candidates = obj.get('candidates') or []
        parts = ((candidates[0].get('content') or {}).get('parts') or []) if candidates else []
        text = ' '.join(x.get('text', '') for x in parts if 'text' in x)
    elif cfg.provider == 'OpenRouter':
        if not cfg.key:
            raise ValueError('Informe a API key do OpenRouter.')
        obj = inference_json('POST','https://openrouter.ai/api/v1/chat/completions', headers={
            'Authorization': 'Bearer ' + cfg.key,
            'Content-Type': 'application/json',
            'HTTP-Referer': 'https://localhost/',
            'X-Title': 'HydraTrainStudio',
        }, json={
            'model': cfg.model.strip(),
            'messages': [{'role': 'user', 'content': [
                {'type': 'text', 'text': prompt},
                {'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + b64}},
            ]}],
            'temperature': 0.2,
            'max_tokens': cfg.max_tokens,
        }, timeout=(15, 240))
        choices = obj.get('choices') or []
        text = (choices[0].get('message') or {}).get('content', '') if choices else ''
        if isinstance(text, list):
            text = ' '.join(p.get('text', '') for p in text if isinstance(p, dict))
    else:
        raise ValueError('Provedor de IA desconhecido.')
    text = re.sub(r'\s+', ' ', str(text)).strip().strip('"\'`')
    if not text:
        raise ValueError('O modelo retornou uma descrição vazia ou bloqueada.')
    if trigger and not text.lower().startswith(trigger.lower()):
        text = f'{trigger}, {text}'
    return text


def render_dataset_image(src: Path, target_size: int, crop: dict,
                         fit_mode: str = 'Recortar 1:1', fmt: str = 'PNG') -> Image.Image:
    with Image.open(src) as raw:
        if getattr(raw, 'is_animated', False):
            raw.seek(0)
        img = opaque_rgb(ImageOps.exif_transpose(raw))
    w, h = img.size
    if fit_mode == 'Recortar 1:1':
        scale = max(0.25, min(1.0, float(crop.get('scale', 1.0))))
        side = max(1, round(min(w, h) * scale))
        cx = min(max(float(crop.get('cx', 0.5)) * w, side / 2), w - side / 2)
        cy = min(max(float(crop.get('cy', 0.5)) * h, side / 2), h - side / 2)
        left = max(0, min(w-side, round(cx - side/2)))
        top = max(0, min(h-side, round(cy - side/2)))
        img = img.crop((left, top, left + side, top + side))
        img = img.resize((target_size, target_size), Image.Resampling.LANCZOS)
    elif fit_mode == 'Encaixar sem cortar':
        img.thumbnail((target_size, target_size), Image.Resampling.LANCZOS)
        blank = Image.new('RGB', (target_size, target_size), (128, 128, 128))
        blank.paste(img, ((target_size-img.width)//2, (target_size-img.height)//2))
        img = blank
    elif fit_mode == 'Manter proporção':
        if max(w, h) > target_size:
            img.thumbnail((target_size, target_size), Image.Resampling.LANCZOS)
        # Don't upscale small sources to avoid phantom detail.
    else:
        raise ValueError('Modo de corte inválido.')
    return img


