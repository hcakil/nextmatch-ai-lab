"""Print the email workflow graph as Mermaid text (HF Agents Course, Unit 2.3).

The course calls `draw_mermaid_png()`, which shows an image inside a notebook.
In a plain script it only returns PNG bytes and needs the mermaid.ink web
service. `draw_mermaid()` returns the same diagram as text: no network, no
extra dependency. Paste the output into https://mermaid.live to see it.

Run from `learning/`:
    uv run python hf-agents-course/langgraph-email/visualize_graph.py
"""

from email_workflow import compiled_graph

print(compiled_graph.get_graph().draw_mermaid())
