# Project prompts

For a new project, start with step 1 and replace the bracketed text. For a working project, use the prompts for service integration, iteration, or bug fixes. Use either language. Maintained repository files use English. Keep both language examples in this file.

At the end of each round, ask the agent to run the checks that apply, report the actual outcomes, and give steps you can repeat.

## 1. Describe the goal

### English

```text
I want to build [tool or app] for [people] to solve [problem].
When a user [does something or provides an input], they should see [result].
The first version includes [required behavior]. This round excludes [out-of-scope items].

Read AGENTS.md and the existing project docs first. Record confirmed requirements
in docs/PROJECT.md. If an essential question remains, explain what it affects.
Mark the other open items as pending. Before this round ends, check whether the
requirements have clear expected results and tell me the outcome.
```

### Chinese

```text
我想做[工具或应用]，解决[什么问题]，给[谁]用。
比如，当用户[输入什么或做什么]，应该看到[什么结果]。
第一版包含[必须做的事]。本次排除[暂时不用做的事]。

请先读 AGENTS.md 和现有项目文档。把已确认的需求写入 docs/PROJECT.md，
如果有关键问题，请说明它会影响什么。其余未定项标为待定。
这轮结束前，核对需求是否有明确的预期结果，并在对话中告诉我核对结果。
```

## 2. Choose an approach

### English

```text
Read docs/PROJECT.md and suggest the best approach to build and maintain this.
Explain the languages and tools, the user entry point, how the input flows
through the system, and what the user gets.
List new dependencies and why they are needed. If Python fits, say whether one file is enough.

Record the plan, file responsibilities, and trade-offs in docs/ARCHITECTURE.md
as pending approval. Walk through the examples from step 1. Tell me what would
work and what is missing. Wait for my approval before installing dependencies
or writing the implementation.
```

### Chinese

```text
请根据 docs/PROJECT.md，推荐一种最优、以后也容易修改和维护的方案。
告诉我用哪些语言和工具，用户从哪里开始操作，输入会经过哪些步骤，最后会得到什么。
列出需要新装的依赖和它们的用途。若适合用 Python，说明一个文件是否够用。
把推荐方案、文件分工和关键取舍写入 docs/ARCHITECTURE.md，标为待确认。
这轮结束前，沿着第 1 步的例子逐条检查方案能否得到预期结果，并告诉我缺什么。
等我确认方案后再安装新依赖和写实现。
```

## 3. Implement and verify the workflow

### English

```text
I approve the plan from the previous round and authorize its named project-local
dependencies, local development, and tests.
Continue until the agreed first-version workflows accept input and produce the
expected results through the normal user entry point.
For complex work, first report the full plan and acceptance criteria for each
part. Report all parts when a part starts or finishes, the plan changes, or a
blocker appears. Keep the task record in sync.

Before this round ends, run each core workflow through the normal entry point.
Give the actual commands or steps, sample inputs, and outputs. Check the output
structure and content, then run the relevant tests.
Tell me what is implemented, how to repeat it, and which checks passed, failed,
or did not run. Mark incomplete core workflows, explain what is blocking them,
and finish the independent work.
Record setup, use, and verification in docs/DEVELOPMENT.md. Update the related
architecture, task record, and English README.md.
```

### Chinese

```text
我确认采用你上一轮推荐的方案，授权安装方案明确列出的项目本地依赖，并进行本地开发和测试。
请接着实现，直到第一版约定的核心流程都能从正常入口接收输入、处理数据并给出预期结果。
复杂任务必须先在对话中列出完整计划和每部分的验收条件。每开始或完成一部分、计划变动或遇到阻碍时，主动告诉我哪些已完成、正在做、还没开始或受阻，并更新任务记录。

这轮结束前，请从我实际会用的入口逐条跑通核心流程。给出你使用的命令或操作步骤、样例输入和实际输出，核对结果的结构与内容，再跑相关测试。
请直接告诉我本轮实现了什么、我怎么复现、哪些检查通过、失败或未执行。
核心流程未跑通时标明未完成、原因和继续所需的条件，先完成其余能做的部分。
把启动、操作和验证方法写入 docs/DEVELOPMENT.md，并更新相关架构、任务记录和英文 README.md。
```

## 4. Connect a real service when needed

### English

```text
I want to connect the real [service]. I already have a .env file with [parameters].
Check the service's official documentation first. List what each item is for,
whether it is required, how to get or configure it, who will do it, and what
is still missing.

- List accounts, projects, test environments, features to enable, and permissions.
- Give endpoints, versions, resource IDs or models, and any required callback URL.
- Explain authentication, environment variable names, and where to create and
  store credentials. Provide a secret-free .env.example with safe setup steps.
- List the test data, targeted resources, possible costs, and external writes.

Finish work within the current authorization. Explain what each missing item blocks.
Before this round ends, run the workflow with a local mock or an approved test
environment. Report what was verified and what remains. Mark the real integration
as pending if only a mock ran. Paid calls, real sending, and production access or
writes need explicit authorization.
```

### Chinese

```text
我要接入真实的[服务名称]。目前已经存在.env环境，其中包含[参数]。
请先核对该服务的官方文档，再列一份接入清单。对每项说明用途、是否必需、怎么取得或配置、由谁准备，以及目前还缺什么。

- 列出需要的账号或项目、测试环境、要开通的功能，以及需要的权限。
- 给出需要的接口地址、版本、资源 ID 或模型。需要登录回调时给出回调地址。
- 说明认证方式、要设置的环境变量名、凭证获取入口和存放位置。
  请提供没有真实密钥的 .env.example，告诉我怎么安全配置。
- 说明会用哪些测试数据、操作哪个资源，以及可能产生的费用或外部写入。

先完成当前授权范围内能做的实现和配置说明。缺项时告诉我它卡住了哪一步。
这轮结束前，用本地模拟服务或已获授权的测试环境跑一遍，报告验证了什么、还有什么待验证。
只跑了模拟服务时，把真实接入标为待验证。
付费调用、真实发送、生产访问或写入需要明确授权。
```

## 5. Iterate on a working project

### English

```text
I want to [adjust a detail, add a feature, or clean up code] in [page, feature, or file].
Current behavior is [behavior]. Expected behavior is [target]. Preserve [existing behavior or interface].
For example, when I [perform an action or enter an input], I expect [result].
For cleanup, specify which part is hard to read and preserve external behavior.

Inspect the implementation and tests first. Make the smallest complete change.
Before this round ends, run the example and check related existing behavior.
Tell me what changed, how to repeat it, the actual results, and what was not
verified. Update the affected docs.
```

### Chinese

```text
这次我想[调整细节、增加功能或整理代码]，涉及[页面、功能或文件]。
现在是[当前表现]，我期望[目标表现]，要保留[原有行为或接口]。
例如我[执行一个操作或输入一个样例]，应该得到[预期结果]。
如果是整理代码，请让[难懂或重复的部分]更好读，并保持对外行为。

请先看现有实现和测试，再完成满足要求的最小改动。
这轮结束前，实际试一次上面的例子，并检查相关旧功能。告诉我改了什么、
怎么复现、实际结果和未验证项。同步更新受影响的文档。
```

## 6. Reproduce and fix a problem

### English

```text
In [environment] I ran [command or action]. I expected [result] and got [actual result].

Try to reproduce the issue, find its cause, and fix it. If a test can reproduce
the issue, add a regression test that catches it.
Before this round ends, repeat the original steps and check related behavior.
Report the cause, the fix, the steps you ran, and what remains unverified.
Update the relevant docs.
```

### Chinese

```text
我在[运行环境]执行了[操作或命令]，预期应该是：[应该发生什么]，实际却是：[发生了什么]。

请先尝试复现，找到原因后修复。能用自动测试复现时，加一个能捕捉这个问题的测试。
这轮结束前，用原步骤再试一次，并检查受影响的功能。告诉我原因、修复结果、实际运行过的步骤和仍待验证的部分，并更新相关文档。
```

See the [GitHub guide](GITHUB.md) for upload and publishing steps.
