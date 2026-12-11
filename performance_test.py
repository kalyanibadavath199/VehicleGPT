import time
import statistics
import requests

API_URL = "http://127.0.0.1:8000/ask"

questions = [
    "What is the latest battery temperature?",
    "What is the latest battery level?",
    "Why has fuel efficiency decreased in the recorded data?",
    "Which error code appears in the latest records?",
    "Summarize the vehicle data."
]

print("Running warm-up request...")

try:
    response = requests.post(
        API_URL,
        json={"question": questions[0]},
        timeout=120
    )
    response.raise_for_status()
    print("Warm-up successful!")
except requests.RequestException as error:
    print("Backend/API error:", error)
    raise SystemExit(1)

times = []

for number, question in enumerate(questions, start=1):
    start = time.perf_counter()

    try:
        response = requests.post(
            API_URL,
            json={"question": question},
            timeout=120
        )
        elapsed = time.perf_counter() - start
        response.raise_for_status()
        result = response.json()
        times.append(elapsed)

        print(f"\nTest {number}: {question}")
        print(f"Response time: {elapsed:.2f} seconds")
        print("Answer:", result.get("answer", result))

    except requests.RequestException as error:
        print(f"Test {number} failed:", error)

if times:
    print("\n===== PERFORMANCE RESULTS =====")
    print(f"Successful tests: {len(times)}/{len(questions)}")
    print(f"Average time: {statistics.mean(times):.2f} seconds")
    print(f"Fastest time: {min(times):.2f} seconds")
    print(f"Slowest time: {max(times):.2f} seconds")
    print(f"Under 2 seconds: {sum(t < 2 for t in times)}/{len(times)}")
