import requests
import os
import subprocess
from gtts import gTTS
from PIL import Image, ImageDraw

TOPIC = os.environ.get(
    "SHORT_TOPIC",
    "3 astuces rapides pour garder sa concentration au quotidien",
)


HF_TOKEN = os.environ.get("HF_TOKEN", "")


def generate_script(topic: str) -> str:
    fallback_text = (
        f"Voici {topic}. "
        "Première astuce : isolez une tâche prioritaire pendant vingt minutes sans notification. "
        "Deuxième astuce : notez vos idées dès qu'elles arrivent pour garder l'esprit clair. "
        "Troisième astuce : faites une pause courte avant d'enchaîner."
    )

    if not HF_TOKEN:
        return fallback_text

    url = "https://api-inference.huggingface.co/models/](https://api-inference.huggingface.co/models/"
    headers = {
        "Authorization": f"Bearer {HF_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "meta-llama/Llama-3.2-3B-Instruct",
        "messages": [
            {
                "role": "user",
                "content": (
                    f"Écris un script court en français (environ 80 mots) pour un YouTube Short sur : {topic}. "
                    "Donne uniquement le texte à lire à voix haute, sans titre ni mise en forme."
                ),
            }
        ],
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=45)
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"].strip()
        return content.replace('"', "") if content else fallback_text
    except requests.exceptions.HTTPError as e:
        detail = e.response.text if e.response is not None else str(e)
        print(f"Repli texte utilisé ({e} | {detail})")
        return fallback_text
    except Exception as e:
        print(f"Repli texte utilisé ({e})")
        return fallback_text


def generate_background_image(output_path: str = "bg_vertical.png") -> str:
    width, height = 1080, 1920
    img = Image.new("RGB", (width, height), color=(22, 28, 45))
    draw = ImageDraw.Draw(img)
    draw.rectangle([90, 320, width - 90, height - 320], outline=(80, 140, 255), width=6)
    img.save(output_path)
    return output_path


def generate_voiceover(text: str, output_path: str = "voice.mp3") -> str:
    try:
        tts = gTTS(text=text, lang="fr", slow=False)
        tts.save(output_path)
        if os.path.exists(output_path) and os.path.getsize(output_path) > 500:
            return output_path
    except Exception as e:
        print(f"Avertissement gTTS ({e}), repli audio silencieux.")

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=44100:cl=mono",
            "-t",
            "10",
            "-q:a",
            "9",
            output_path,
        ],
        check=True,
    )
    return output_path


def build_video(
    image_path: str,
    audio_path: str,
    caption_text: str,
    output_path: str = "short_output.mp4",
):
    cmd = [
        "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        image_path,
        "-i",
        audio_path,
        "-vf",
        "scale=1080:1920",
        "-c:v",
        "libx264",
        "-tune",
        "stillimage",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-pix_fmt",
        "yuv420p",
        "-shortest",
        output_path,
    ]
    subprocess.run(cmd, check=True)

def main():
    script_text = generate_script(TOPIC)
    image_path = generate_background_image()
    audio_path = generate_voiceover(script_text)
    build_video(image_path, audio_path, script_text)
    print("Vidéo générée avec succès : short_output.mp4")


if __name__ == "__main__":
    main()
