import os
import subprocess
import requests
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont

HF_TOKEN = os.environ.get("HF_TOKEN")
if not HF_TOKEN:
    raise ValueError("La variable d'environnement HF_TOKEN est manquante.")

HEADERS = {"Authorization": f"Bearer {HF_TOKEN}"}

TOPIC = os.environ.get(
    "SHORT_TOPIC",
    "3 astuces rapides pour garder sa concentration au quotidien"
)


def generate_script(topic: str) -> str:
    url = "https://router.huggingface.co/hf-inference/models/mistralai/Mistral-7B-Instruct-v0.3"
    prompt = (
        f"[INST] Écris un script de YouTube Short dynamique en français sur : '{topic}'. "
        "Contraintes : environ 80 à 100 mots, phrase d'accroche forte dès la première seconde, "
        "pas de didascalies ni de titres, uniquement le texte à lire à voix haute. [/INST]"
    )
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": 200,
            "temperature": 0.7,
            "return_full_text": False,
        },
    }
    response = requests.post(url, headers=HEADERS, json=payload, timeout=60)
    response.raise_for_status()
    data = response.json()
    text = data[0]["generated_text"].strip()
    return text.replace('"', "")


def generate_background_image(topic: str, output_path: str = "bg_vertical.png") -> str:
    url = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"
    prompt = (
        f"Vertical 9:16 modern minimalist editorial illustration about {topic}, "
        "clean lighting, high contrast, no text, no watermark"
    )
    payload = {"inputs": prompt}
    response = requests.post(url, headers=HEADERS, json=payload, timeout=120)
    response.raise_for_status()

    raw_path = "bg_raw.png"
    with open(raw_path, "wb") as f:
        f.write(response.content)

    # Conversion / recadrage strict en 1080x1920 (format Short 9:16)
    img = Image.open(raw_path).convert("RGB")
    target_w, target_h = 1080, 1920
    img_ratio = img.width / img.height
    target_ratio = target_w / target_h

    if img_ratio > target_ratio:
        new_h = target_h
        new_w = int(new_h * img_ratio)
    else:
        new_w = target_w
        new_h = int(new_w / img_ratio)

    img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    img = img.crop((left, top, left + target_w, top + target_h))

    # Léger assombrissement pour améliorer la lisibilité du texte
    overlay = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 90))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    img.save(output_path)
    return output_path


def generate_voiceover(text: str, output_path: str = "voice.mp3") -> str:
    tts = gTTS(text=text, lang="fr", slow=False)
    tts.save(output_path)
    return output_path


def build_video(image_path: str, audio_path: str, caption_text: str, output_path: str = "short_output.mp4"):
    # Échappement basique pour le filtre drawtext de FFmpeg
    safe_caption = (
        caption_text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("\n", " ")
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-i", image_path,
        "-i", audio_path,
        "-vf",
        (
            "scale=1080:1920,"
            f"drawtext=text='{safe_caption}':fontcolor=white:fontsize=46:"
            "box=1:boxcolor=black@0.55:boxborderw=24:"
            "x=(w-text_w)/2:y=(h-text_h)/2:line_spacing=12"
        ),
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        output_path,
    ]
    subprocess.run(cmd, check=True)


def main():
    print(f"Sujet : {TOPIC}")
    script_text = generate_script(TOPIC)
    print(f"Script généré :\n{script_text}\n")

    image_path = generate_background_image(TOPIC)
    audio_path = generate_voiceover(script_text)
    build_video(image_path, audio_path, script_text)
    print("Vidéo générée avec succès : short_output.mp4")


if __name__ == "__main__":
    main()
