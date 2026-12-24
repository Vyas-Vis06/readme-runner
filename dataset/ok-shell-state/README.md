# Shell state

## Setup

```console
$ python -m venv env
$ . env/bin/activate
(env) $ mkdir data && cd data
(env) $ export STAGE=demo
```

## Usage

The virtual environment, folder and variable from above must still be active.

```console
$ test "$STAGE" = demo && test "$(basename "$PWD")" = data
$ python -c "import sys; assert sys.prefix != sys.base_prefix; print('ready')"
ready
$ cat > note.txt <<END
> two words
> END
$ wc -w \
>   note.txt
2 note.txt
```
