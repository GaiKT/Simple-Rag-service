import httpx
import sys

API_URL = "http://localhost:8000"
history: list[tuple[str, str]] = []


def ask(message: str) -> str:
    response = httpx.post(
        f"{API_URL}/chat",
        json={"message": message, "history": history},
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["answer"]


def main():
    try:
        health = httpx.get(f"{API_URL}/health", timeout=5)
        info = health.json()
        print(f"Connected. {info['doc_chunks']} chunks indexed.")
    except Exception:
        print("Cannot connect to API. Run: uvicorn main:app --reload")
        sys.exit(1)

    print("Commands: 'exit' to quit, 'clear' to reset history.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nBye!")
            break

        if not user_input:
            continue
        if user_input.lower() == "exit":
            print("Bye!")
            break
        if user_input.lower() == "clear":
            history.clear()
            print("History cleared.\n")
            continue

        try:
            answer = ask(user_input)
            print(f"\nBot: {answer}\n")
            history.append((user_input, answer))
        except httpx.HTTPStatusError as e:
            print(f"Error: {e.response.json().get('detail', str(e))}\n")
        except Exception as e:
            print(f"Error: {e}\n")


if __name__ == "__main__":
    main()
