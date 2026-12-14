# LinkedIn draft

I completed NVIDIA’s Building LLM Applications With Prompt Engineering course and wanted to apply what I learned in a small project. As a Diploma in Applied AI & Analytics student at Republic Polytechnic, I built **Agent Arena**, a playground where two agents try to collect energy cores and reach extraction.

I used LangChain to connect the model to a few specific tools. Each tool checks the game rules in Python and returns a result. In live mode, the NVIDIA model uses those results to choose what to do next. There is also a key-free demo so anyone can see the tool calls and replay the decisions.

In the Python demo, the shortest-route policy extracted on one of four seeds, while the energy-aware policy extracted on all four. In my separate NVIDIA live trials, I updated the prompt after seeing the agent repeatedly walk into walls. The revised prompt made more invalid calls on both seeds, and both profiles ran out of energy. That helped me see why it is worth checking real tool results when testing a prompt change.

Working on this made it easier to understand how an agent could fit into tasks like retrieving warehouse stock or completing approved steps in a support workflow.

[Try Agent Arena](https://btyj-agent-arena.streamlit.app/) · [View the GitHub project](https://github.com/btyj2005/Agent-Arena)
