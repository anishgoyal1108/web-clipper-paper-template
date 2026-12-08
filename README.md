# web-clipper-paper-template

A template for the [Obsidian Web Clipper](https://github.com/obsidianmd/obsidian-clipper) that turns a paper's web page into a literature note: title, authors, year, venue, DOI or arXiv id, abstract, links, and whatever you highlighted on the page. It works on arXiv, Nature, APS, Science, IEEE, ACL, NeurIPS, PMLR, JMLR, CVF, PubMed, bioRxiv, Hugging Face paper pages, and any page with citation meta tags or a DOI in its URL.

![The note the template makes from a Nature Photonics article page](docs/note.png)

The template language has enough sharp edges that I stopped trusting edits made by hand, so the template is written by a small generator, and a test bench renders it with Web Clipper's own engine against saved publisher pages.

## Install

In Web Clipper's settings, open Templates, choose Import and pick `Paper.json`. It triggers by itself on the sites above. New notes go to `Literature/Inbox` and are named `Lastname - Year - Title`.

## Change it

The settings are constants at the top of `Paper.gen.py`: the folder, the callout type for highlights, an optional library proxy prefix (it adds a "Library access" link to every note that is not from arXiv) and an optional last line for the Source callout. Then:

```sh
python3 Paper.gen.py     # rewrites Paper.json
```

and import it again. The comment at the top of the generator lists what I learned about the template engine the hard way. The main one: the template has no Web Clipper properties and writes the frontmatter in the note body, because Firefox limits a synced template to 8192 bytes and every property would repeat the metadata lookups.

## Test bench

Needs Node and npm.

```sh
cd test
./setup.sh             # clones Web Clipper 1.7.1 and builds the harness against its engine
./fetch-fixtures.sh    # saves ten public paper pages with curl; five stand-ins are in the repo
./run.sh               # renders every page into out/ and prints the stored size
```

```
arxiv     TRIGGER: yes | NAME: Vaswani - 2017 - Attention Is All You Need
nature    TRIGGER: yes | NAME: Shen - 2017 - Deep learning with coherent nanophotonic circuits
aps       TRIGGER: yes | NAME: Ozawa - 2019 - Topological photonics
acl       TRIGGER: yes | NAME: Devlin - 2019 - BERT Pre-training of Deep Bidirectional Transformers for Language Understanding
pubmed    TRIGGER: yes | NAME: Jumper - 2021 - Highly accurate protein structure prediction with AlphaFold
...
compressed 2429 chars, quota size 6980 / 8192 bytes
```

Each note is rendered with the two sample highlights in `hl.json`. The stand-ins (`atypon`, `ieee`, `pubmed`, `hf`, `biorxiv`) are short hand-written pages with the meta tags those sites use, for sites that refuse curl. `CLIPPER_TAG=1.8.6 ./setup.sh` builds against another release; 1.8.6 renders the same notes.

The template was written against Web Clipper 1.7.1. With 1.7.1 the bench also prints a "join filter" JSON warning for single-author pages; the notes come out right.
