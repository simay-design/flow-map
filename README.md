# Flow map

Write the pages of a product as plain text and get one HTML page with a clickable map.

![A map of the approval queue, with pages, buttons and the links between them](docs/map.png)

**[Open this map](https://simay-design.github.io/flow-map/examples/approval-queue.html)**, or make it yourself:

```sh
python3 flowmap.py examples/approval-queue.txt
```

It needs Python 3.9 or newer and nothing else. The result is a single file you can open, send or host anywhere.

## Why text

At Astro Studio we map a product before we draw its screens. A text file is quick to change, a pull request shows what moved, and an AI agent can read and write it as easily as we can.

## The format

```
title: Coffee order
intro: Order ahead and skip the line.

# Ordering
## page menu | Menu | What you can order today
  filter Milk | later | ask=Do people filter, or just scroll?
  component Drink | to=drink
## page drink | One drink
  button Add to order | to=added | note=Shows the price, so there is no surprise later.
## toast added | Added
  link Undo | to=drink
```

- `# Name` starts a group. Add `| row=2` to put it on the next row.
- `## kind id | Name | Description` starts a column.
- Lines below it are indented with two spaces for each level: `kind Name | Description`.
- The kinds are page, section, button, link, component, filter, select, tabs, toast, dialog, service, process and external.
- `to=` says where something leads. Separate more than one id with commas.
- `id=` gives an item a name, so other items can lead to it.
- `note=` adds a yellow note, usually the reason for a decision.
- `ask=` marks an open question. All of them are listed together under the map.
- `later` means it is not in the first version.
- Lines that start with `//` are ignored.

## Design decisions

**Open questions are part of the map.** If they live somewhere else, it is easy to build something nobody has decided. Here they stay visible until someone answers them.

**Mistakes come all at once, with a suggestion.** This helps people, and it helps agents even more, because they can fix the whole file in one go:

```
menu.txt, line 6: "buton" is not a kind. Did you mean "button"?
menu.txt, line 9: to=drnk leads nowhere. Did you mean "drink"?
```

`python3 flowmap.py --check menu.txt` only looks for mistakes and writes nothing.

**Everything is also there as text.** The map is a drawing, and not everyone can use a drawing. The same content is below it as a table and as lists.

## How it was built

This was designed at Astro Studio, where we use an earlier Turkish version for our own products. The code was written with Claude Code. The tests run with `python3 test_flowmap.py`.
