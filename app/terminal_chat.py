# Jednoduchý chat v terminálu. Spuštění (ze složky F:\AI\Asistent):
#   .venv\Scripts\python -m app.terminal_chat
from app.ollama_klient import OllamaChyba, posli_chat

MODEL = "qwen3:4b"


def main():
    print(f"Chat s modelem {MODEL}. Pro konec napiš: konec")
    historie = []  # sem si pamatujeme celou konverzaci, aby model věděl, o čem byla řeč

    while True:
        text = input("\nTy: ").strip()
        if text.lower() == "konec":
            break
        if not text:
            continue  # prázdnou zprávu modelu neposíláme

        historie.append({"role": "user", "content": text})
        try:
            odpoved = posli_chat(MODEL, historie)
        except OllamaChyba as chyba:
            print(f"[Chyba] {chyba}")
            historie.pop()  # zprávu, na kterou nepřišla odpověď, zapomeneme
            continue

        historie.append({"role": "assistant", "content": odpoved})
        print(f"\n{MODEL}: {odpoved}")


if __name__ == "__main__":
    main()
