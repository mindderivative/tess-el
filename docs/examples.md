# Examples

Eleven small expressions of the kind a slot holds, with what they give. Every block on this page runs
in the test suite (`tests/test_examples.py`), so the output shown is the output you get.

Each example compiles the text once and evaluates it against a scope, a mapping of the names the
host provides:

```pycon
>>> import tess_el
>>> def run(text, **names):
...     return tess_el.compile_expression(text, language="0.1").evaluate(tess_el.MapScope(names))
```

## 1. A value with a fallback

```pycon
>>> run("battery if battery is not None else 0", battery=63)
63
>>> run("battery if battery is not None else 0", battery=None)
0
```

## 2. Text from values

```pycon
>>> run("f'Battery {battery}% ({state})'", battery=63, state="discharging")
'Battery 63% (discharging)'
```

## 3. A condition

```pycon
>>> run("battery < 20 and not charging", battery=15, charging=False)
True
```

## 4. Choosing a word, two ways

`a if c else b` and `c ? a : b` mean the same.

```pycon
>>> run("'low' if battery < 20 else 'ok'", battery=15)
'low'
>>> run("battery < 20 ? 'low' : 'ok'", battery=80)
'ok'
```

## 5. Arithmetic

```pycon
>>> run("(width - 2 * pad) // 3", width=400, pad=8)
128
```

## 6. A path into the host's data

```pycon
>>> run("battery.percent > 50", battery={"percent": 63})
True
```

## 7. A built-in function and a method

```pycon
>>> run("clamp(round(level * 100), 0, 100)", level=0.436)
44
>>> run("title.strip().upper()", title="  terminal ")
'TERMINAL'
```

## 8. A list from a list

```pycon
>>> run(
...     "[w.name for w in workspaces if w.windows > 0]",
...     workspaces=[{"name": "a", "windows": 2}, {"name": "b", "windows": 0}],
... )
['a']
```

## 9. A mistake in a name

An error says where it is and what was meant, and carries no stack trace of TEL's own frames.

```pycon
>>> try:
...     run("batery + 1", battery=63)
... except tess_el.TelError as error:
...     print(error.render())
1:1: 'batery' is not defined (did you mean 'battery')
    batery + 1
    ^^^^^^
```

## 10. A mistake in a type

```pycon
>>> try:
...     run("'Level: ' + level", level=7)
... except tess_el.TelError as error:
...     print(error.render())
1:1: cannot use + on str and int (convert the number with str(), or the text with int() or float())
    'Level: ' + level
    ^^^^^^^^^^^^^^^^^
```

## 11. A function the host provides

A translation function such as `T` needs no change to the language: the host registers it with
`functions=`, and the call passes plain values, including keyword arguments, which the host
function receives as its keyword arguments. The editor functions take the same names, so `T` is
completed and explained too.

```pycon
>>> catalog = {"Cancel": "Abbrechen"}
>>> def T(msgid, plural=None, n=None, context=None, **params):
...     text = catalog.get(msgid, msgid) if plural is None or n == 1 else plural
...     return text.format_map({**params, **({"n": n} if n is not None else {})})
>>> def show(text, **names):
...     expression = tess_el.compile_expression(text, language="0.1", functions={"T": T})
...     return expression.evaluate(tess_el.MapScope(names))
>>> show("T('Cancel')")
'Abbrechen'
>>> show("T('{n} file', 'files', count, count=count)", count=3)
'files'
>>> show("T('Hello {name}', name=user.name)", user={"name": "Ada"})
'Hello Ada'
>>> [item.label for item in tess_el.completions("T", functions=["T"])][:1]
['T']
```
