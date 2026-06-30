from detector import llm_detection_signal

text = """
The sun dipped below the horizon, painting the sky in hues of amber and rose.
I sat on the porch, coffee in hand, watching the neighborhood slowly go quiet.
"""

result = llm_detection_signal(text)

print(result)