# NVIDIA learning mapping

The 22-slide deck and extracted original notebooks informed the design. The lesson content, examples and assessment assets remain outside the project.

| Notebook | How Agent Arena applies it |
| --- | --- |
| 11-Nvidia-NIM | Switch between a hosted NIM model and an operator-configured endpoint |
| 13-Hello-LangChain | Instantiate ChatNVIDIA with an explicit model and inference settings |
| 14-Streaming-and-Batching | Show bounded, incremental results in the UI and run paired trials through a CLI |
| 15-Iterative-Prompting | Compare a baseline and revised instruction using the same map conditions |
| 16-Prompt-Templates | Reuse templates for system, mission and report messages |
| 21-LCEL and 22-Runnable-Functions | Pipe preparation, formatting, model calls and parsing together |
| 23-Combining-Chains and 24-Parallel-Chains | Prepare outcome and efficiency analyses in separate parallel branches |
| 31-Human-and-AI-Messages | Use a human mission message and assistant example responses |
| 32-Few-Shot-Prompting | Supply original observation and action examples |
| 33-System-Message | Put shared rules and strategy into the system prompt |
| 34-Chain-of-Thought and 35-Reasoning-Models | Focus the lesson on observable evidence. The interface displays tool selections and results |
| 36-Chatbots | Carry message history across turns for each independent agent |
| 41-Structured-Output and 42-Pydantic | Parse a report into bounded Pydantic fields and validate tool arguments |
| 43-Document-Tagging | Reuse a schema to separate report comparison, limitation and next trial |
| 51-Tool-Calling | Define tools with @tool and Pydantic. create_agent invokes the model's bind_tools implementation |
| 52-Agents | Build the model-to-tool loop with create_agent |

The course uses Nemotron 3 Super for the tool lessons and Nemotron 3.5 Lightning in several earlier lessons. NVIDIA lists tool calling for [Nemotron 3 Super](https://build.nvidia.com/nvidia/nemotron-3-super-120b-a12b) and [Nemotron 3.5 Lightning](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b). See also the [LangChain create_agent reference](https://reference.langchain.com/python/langchain/agents/factory/create_agent).
