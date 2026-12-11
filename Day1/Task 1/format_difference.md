# OpenAI vs Anthropic SDK – Format Differences

| Feature | OpenAI SDK | Anthropic SDK |
|---|---|---|
| Python package | openai | anthropic |
| Client creation | OpenAI(api_key=...) | Anthropic(api_key=...) |
| API method | client.chat.completions.create() | client.messages.create() |
| Model parameter | model | model |
| Message format | Role-based messages | Role-based messages |
| System prompt | Included in messages using system role | Separate system parameter |
| Maximum tokens | max_tokens | max_tokens |
| Response access | response.choices[0].message.content | response.content[0].text |
| Input tokens | response.usage.prompt_tokens | response.usage.input_tokens |
| Output tokens | response.usage.completion_tokens | response.usage.output_tokens |

## Conclusion

OpenAI and Anthropic SDKs use different request and response formats. OpenAI uses chat completions, whereas Anthropic uses messages API. Both provide token usage information.

**Implementation note:** This assignment was executed using the Gemini API as instructed. The actual OpenAI and Anthropic SDK calls were not executed because separate provider API keys were not provided.