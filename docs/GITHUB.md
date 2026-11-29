# Upload and reuse

The agent maintains the documentation. Uploading requires explicit authorization. You may still need to sign in, create credentials, or confirm a web action.

## Upload a template

Create an empty repository on GitHub without generating a README, license, or Git ignore file. Give the agent a prompt such as the one below.

```text
Upload the current template to my repository [exact URL], branch [branch].
I authorize checking local state, staging and committing these changes,
setting the named remote, and pushing to the given branch.
First check that the rules match, links resolve, and the diff contains no sensitive data.
Preserve existing changes and history. Reuse an existing Git repository.
Do not overwrite an unknown remote or force-push.
Tell me exactly what I need to do if a login or web action is required.
```

To do this yourself, inspect the diff and replace the example URL. Skip initialization and remote setup for a repository that already has them.

```powershell
git init -b main
git status --short
git add .
git diff --cached
git commit -m "chore: update agentic coding template"
git remote add origin https://github.com/YOUR_USERNAME/agentic-coding-template.git
git remote -v
git push -u origin main
```

If Git asks for an identity, set your name and commit email in this repository. Follow the sign-in prompt and keep tokens out of commands, URLs, and files. If the remote has existing content, or an `origin` is already set, inspect it before pushing.

After the push, go to **Settings → General** and enable **Template repository** if this is meant to be reused as a template. Review the rule check in **Actions**. Configure a ruleset or branch protection separately if a passing check should block merges.

## Use the template for a new project

Choose **Use this template → Create a new repository** on GitHub, then clone the new repository.

```powershell
git clone https://github.com/YOUR_USERNAME/my-project.git
Set-Location my-project
git remote -v
```

You can also clone the template into a new folder, rename the original remote to `template`, and add a new `origin`. This preserves the template history. Check the destination before pushing. Keep the existing `.git` directory and history.

Start with the [step-by-step prompts](PROMPTS.md). The agent updates code and documentation as the project grows. Changes to the template do not automatically reach projects created from it.

See GitHub's guides for [uploading local code](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github), [creating a template repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-template-repository), and [using a template](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template).
