# Sources and design notes

The sources below were reviewed on 2026-11-18. The template was simplified on 2026-11-21 to match the user's preferences. This is a summary of design choices. The template does not require the third-party tools below.

## Official sources

| Source | What informed this project |
| --- | --- |
| [OpenAI AGENTS.md guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md) | Repository, directory, global, and override instruction discovery. |
| [OpenAI Harness engineering](https://openai.com/index/harness-engineering/) | Store project knowledge in the repository and keep entry points concise. |
| [GitHub repository instructions](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/add-custom-instructions/add-repository-instructions) and [support matrix](https://docs.github.com/en/copilot/reference/custom-instructions-support) | Provide a Copilot entry point and distinguish client and feature support. |
| [VS Code custom instructions reference](https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference) | Check which files and links a client actually read. |
| [Claude Code best practices](https://claude.com/blog/best-practices-for-claude-code) | Keep persistent instructions concise, provide checks, and distinguish guidance from enforcement. |

Instruction discovery depends on the client. Check which rules and linked files it actually loads, and read local instructions when needed.

## Open source and third-party practices

| Source | What informed this project |
| --- | --- |
| [sammcj/agentic-coding](https://github.com/sammcj/agentic-coding) | Tool-independent rules, small steps, and handoffs. |
| [github/spec-kit](https://github.com/github/spec-kit) | Connect requirements, design, tasks, and checks. |
| [coleam00/context-engineering-intro](https://github.com/coleam00/context-engineering-intro) | Separate requirements, examples, source material, and verification. |
| [Simon Willison, First run the tests](https://simonwillison.net/guides/agentic-engineering-patterns/first-run-the-tests/) | Check the baseline first and choose checks based on risk. |
| [HumanLayer, Writing a good CLAUDE.md](https://www.humanlayer.dev/blog/writing-a-good-claude-md) | Keep persistent rules concise and read detailed references as needed. |

## Template choices

- The agent maintains the relevant docs. The user gives requirements and permission in chat.
- The root rule file generates the full Copilot copy, and CI checks them for agreement.
- Workflow functions, module-level Python helpers, a `main()` entry point, and file structure based on complexity are user preferences.
- Classes, frameworks, models, coverage, and file size are chosen as needed.
- Requirements, actual commands, decisions, and complex task records have separate homes. Prompt and architecture docs bring related guidance together.
- Significant actions need clear authorization. Tool permissions, sandboxing, secrets management, and CI provide separate controls.

## CI sources and license

The workflow uses read-only permissions and the checked upstream revisions below.

- [actions/checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1), `3d3c42e5aac5ba805825da76410c181273ba90b1`.
- [actions/setup-python v7.1.0](https://github.com/actions/setup-python/releases/tag/v7.1.0), `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`.

The template uses the [MIT license](../LICENSE). Follow the original license when reusing third-party code and keep its notices. New project content can use a suitable license with the required notices for reused material.
