"""Check the note skill's dollar-delimited formulas with local KaTeX."""

import json
import re
import subprocess


# Match escaped characters and inline code as whole tokens so their dollars
# cannot open or close formulas. Backtick runs must have matching lengths.
TOKENS = re.compile(r'\\.|(?<!\x60)(\x60+)(?!\x60).*?(?<!\x60)\1(?!\x60)|\$+')

KATEX_CHECK = """
const fs = require('node:fs');
let katex;
try {
  katex = require('katex');
} catch (error) {
  console.error('Could not load local KaTeX: ' + error.message);
  process.exit(2);
}
const formulas = JSON.parse(fs.readFileSync(0, 'utf8'));
const issues = [];
for (const [line, tex, displayMode] of formulas) {
  try {
    katex.renderToString(tex, {displayMode, throwOnError: true, strict: 'ignore', trust: false});
  } catch (error) {
    issues.push([line, error.message]);
  }
}
process.stdout.write(JSON.stringify(issues));
"""


def extract_formulas(rows, fail):
    """Collect inline and display formulas from unfenced Markdown rows."""
    formulas = []
    display_line = None
    display_parts = []
    for number, line in rows:
        start = 0
        inline_start = None
        for match in TOKENS.finditer(line):
            delimiter = match[0]
            if display_line is not None:
                if delimiter == '$$':
                    display_parts.append(line[start:match.start()])
                    formulas.append((display_line, '\n'.join(display_parts), True))
                    display_line = None
                    display_parts.clear()
            elif inline_start is not None:
                if delimiter == '$':
                    formulas.append((number, line[inline_start:match.start()], False))
                    inline_start = None
            elif delimiter == '$$':
                display_line, start = number, match.end()
            elif delimiter == '$':
                inline_start = match.end()
        if display_line is not None:
            display_parts.append(line[start:])
        if inline_start is not None:
            fail(number, 'Unclosed inline math delimiter $')
    if display_line is not None:
        fail(display_line, 'Unclosed display math delimiter $$')
    return formulas


def check_formulas(rows, fail):
    formulas = extract_formulas(rows, fail)
    if not formulas:
        return
    try:
        result = subprocess.run(
            ['node', '-e', KATEX_CHECK],
            input=json.dumps(formulas, ensure_ascii=False),
            encoding='utf-8', capture_output=True, timeout=30,
        )
    except FileNotFoundError as exc:
        raise ValueError('Math check unavailable: Node.js is required for --math') from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError('Math check unavailable: KaTeX timed out') from exc
    if result.returncode:
        raise ValueError(f'Math check unavailable: {result.stderr.strip()}')
    for number, message in json.loads(result.stdout):
        fail(number, message)
