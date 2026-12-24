import unittest

from readmerunner.parser import extract
from readmerunner.rules import python_skip_reason, shell_skip_reason

README = """\
# Use this tool

```bash
echo title is not a section
```

## Installation

```bash
pip install tool
```

### From source

```console
$ git clone https://example.com/tool \\
>   --depth 1
Cloning into 'tool'...
(venv) $ cd tool
```

### Windows

```bash
py -m pip install tool
```

```powershell
pip install tool
```

## Usage

```pycon
>>> import tool
>>> tool.run()
'done'
```

```json
{"not": "a step"}
```

    pip list

## Contributing

```bash
pytest
```
"""


class ExtractTest(unittest.TestCase):
    def setUp(self):
        self.blocks = extract(README)

    def test_selects_only_install_and_usage_blocks(self):
        self.assertEqual([b.kind for b in self.blocks], ["shell", "shell", "shell", "shell", "python", "shell"])

    def test_line_numbers_point_at_the_code(self):
        source = README.splitlines()
        for block in self.blocks:
            first = next(i for i, text in enumerate(block.code.splitlines()) if text.strip())
            typed = block.code.splitlines()[first].strip()
            self.assertIn(typed, source[block.line - 1 + first])

    def test_console_output_is_blanked_not_removed(self):
        clone = self.blocks[1].code.splitlines()
        self.assertEqual(clone[2], "")
        self.assertEqual(clone[3], "cd tool")
        self.assertEqual(clone[1], "  --depth 1")

    def test_heredoc_typed_at_a_prompt_is_kept(self):
        block = extract("## Usage\n```console\n$ cat <<END\n> body\n> END\nbody\n$ ls\n```\n")[0]
        self.assertEqual(block.code, "cat <<END\nbody\nEND\n\nls")

    def test_install_command_inside_a_sentence(self):
        text = "## Installation\n\nFirst line,\nrun `pip install tool` or see `tool`.\n\n## License\n\n`pip install no`\n"
        self.assertEqual([(b.line, b.code) for b in extract(text)], [(4, "pip install tool")])

    def test_python_prompts_are_stripped(self):
        self.assertEqual(self.blocks[4].code, "import tool\ntool.run()\n")

    def test_other_platforms_are_skipped(self):
        self.assertEqual([b.skip for b in self.blocks[2:4]], ["other platform"] * 2)


class SkipRulesTest(unittest.TestCase):
    def test_shell(self):
        cases = {
            "pip install requests": "",
            "sort < names.txt > out.txt": "",
            "sudo apt-get install jq": "needs root",
            "cd x && brew install jq": "other platform",
            "docker run app": "needs Docker",
            "export TOKEN=<your-token>": "needs user-specific value",
            "tool --key YOUR_API_KEY": "needs user-specific value",
            "tool /path/to/file": "needs user-specific value",
            "tool <input>": "needs user-specific value",
            "pip install docker": "",
            "black {source_file}": "needs user-specific value",
            "echo ${HOME} {a,b}": "",
            "pkg install jq": "other platform",
            "yay -S jq": "other platform",
        }
        for command, reason in cases.items():
            self.assertEqual(shell_skip_reason(command), reason, command)

    def test_python(self):
        self.assertEqual(python_skip_reason('html = "<div>"'), "")
        self.assertEqual(python_skip_reason("%load_ext dotenv"), "needs a notebook")
        self.assertEqual(python_skip_reason("a = 5 % 3"), "")
        self.assertTrue(python_skip_reason('Client(api_key="YOUR_API_KEY")'))


if __name__ == "__main__":
    unittest.main()
