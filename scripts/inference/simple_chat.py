#!/usr/bin/env python3
"""
Chat CLI — Phi-3.5-Financial via Ollama
Usage : python scripts/inference/simple_chat.py [--model phi35-financial] [--url http://localhost:11434]
"""

import argparse
import json
import sys
import urllib.request
import urllib.error

DEFAULT_MODEL = "phi35-financial"
DEFAULT_URL = "http://localhost:11434"


def ollama_generate(prompt: str, model: str, base_url: str) -> str:
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{base_url}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return body.get("response", "").strip()
    except urllib.error.URLError as exc:
        raise ConnectionError(
            f"Impossible de joindre Ollama ({base_url}). "
            "Vérifiez qu'Ollama est lancé : ollama serve"
        ) from exc


def check_ollama(base_url: str, model: str) -> None:
    req = urllib.request.Request(f"{base_url}/api/tags", method="GET")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m["name"].split(":")[0] for m in data.get("models", [])]
            model_base = model.split(":")[0]
            if model_base not in models:
                print(
                    f"[AVERTISSEMENT] Le modèle '{model}' n'est pas trouvé dans Ollama.\n"
                    f"  Modèles disponibles : {', '.join(models) or '(aucun)'}\n"
                    f"  Créez-le avec : ollama create {model} -f ollama_server/Modelfile\n"
                )
    except urllib.error.URLError:
        print(
            f"[ERREUR] Ollama ne répond pas sur {base_url}.\n"
            "  Lancez Ollama d'abord : ollama serve\n"
        )
        sys.exit(1)


def start_chat(model: str, base_url: str) -> None:
    print(f"\n=== TechCorp Financial Chat — {model} ===")
    print(f"Serveur : {base_url}")
    print("Tapez 'exit' ou 'quit' pour quitter, Ctrl+C pour interrompre.")
    print("-" * 50)

    while True:
        try:
            user_input = input("\nVous : ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAu revoir.")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "bye", "q"):
            print("Au revoir.")
            break

        print("Assistant (réflexion…)")
        try:
            response = ollama_generate(user_input, model, base_url)
            print(f"Assistant : {response}")
        except ConnectionError as exc:
            print(f"[ERREUR] {exc}")
            break
        except Exception as exc:  # noqa: BLE001
            print(f"[ERREUR inattendue] {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Chat CLI Phi-3.5-Financial via Ollama"
    )
    parser.add_argument(
        "--model", default=DEFAULT_MODEL,
        help=f"Nom du modèle Ollama (défaut : {DEFAULT_MODEL})"
    )
    parser.add_argument(
        "--url", default=DEFAULT_URL,
        help=f"URL du serveur Ollama (défaut : {DEFAULT_URL})"
    )
    args = parser.parse_args()

    check_ollama(args.url, args.model)
    start_chat(args.model, args.url)


if __name__ == "__main__":
    main()
