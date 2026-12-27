# Base62

A small Python Base62 encoder and decoder for nonnegative integers and UTF-8 text.

The encoder uses the following alphabet:

```text
0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz
```

## What it does

- `encode(number)` converts a nonnegative Python integer to a Base62 string.
- `decode(value)` converts a valid Base62 string back to an integer.
- `encode_bytes(data)` and `decode_bytes(value)` convert byte sequences while preserving leading null bytes.
- The command-line interface (`base62.py`) supports integer and UTF-8 text encoding and decoding.

## Requirements

Python 3.11 or newer is required. There are no third-party dependencies.

## Run it

From the project directory:

```bash
python3 base62.py encode <value>
python3 base62.py decode <value>
```

Use `--text` to encode or decode UTF-8 text instead of an integer:

```bash
python3 base62.py encode --text "Hello, world!"
python3 base62.py decode --text <base62-value>
```

Run the test suite with:

```bash
python3 -m unittest -v
```

## Command-line examples

### Integers

Encode the integer `255`:

```bash
$ python3 base62.py encode 255
47
```

Decode `47` back to an integer:

```bash
$ python3 base62.py decode 47
255
```

Other values:

```bash
$ python3 base62.py encode 62
10

$ python3 base62.py decode 10
62

$ python3 base62.py encode 0
0
```

### UTF-8 text

Encode text:

```bash
$ python3 base62.py encode --text "Hello"
5TP3P3v
```

Decode the text:

```bash
$ python3 base62.py decode --text 5TP3P3v
Hello
```

Unicode text is supported as well:

```bash
$ python3 base62.py encode --text "Žilina 🌍"
1Haa06d5LSlPGrsuj

$ python3 base62.py decode --text 1Haa06d5LSlPGrsuj
Žilina 🌍
```

## Python API

```python
from base62 import decode, decode_bytes, encode, encode_bytes

encode(255)                 # "47"
decode("47")                # 255

encode_bytes(b"Hello")      # "5TP3P3v"
decode_bytes("5TP3P3v")     # b"Hello"
```

Leading null bytes are preserved by the byte functions. For example:

```python
encode_bytes(b"\0A")        # "013"
decode_bytes("013")         # b"\0A"
```

## Alphabet and validation

The Base62 alphabet is case-sensitive. Invalid characters such as `!`, whitespace, or characters outside the alphabet raise a `ValueError`. Negative integers are rejected, and empty decoded strings are invalid in integer mode.

## Learning project

The [Slovak VS Code and Codex lesson](docs/Base62-VSCode-Codex-SK.html) outlines a URL shortener built on the codec. Download the HTML and open it locally to use the checklist. The HTTP endpoints in the lesson are planned exercises.

## License

See [LICENSE](LICENSE) for license information.
