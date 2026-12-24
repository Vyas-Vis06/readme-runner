| Repository | Verdict | Line | Cause | Failing step | Static baseline lines |
| --- | --- | --- | --- | --- | --- |
| [Delgan/loguru](https://github.com/Delgan/loguru/blob/4633610b8b1c9323c1676605a449ac4d9ab6d866/README.md) | defect | 122 | syntax | `version, feature = 3.14, "t-strings"` |  |
| [Textualize/rich](https://github.com/Textualize/rich/blob/7d1483398facc2a90e7dd247cf5a355980fb2d97/README.md) | pass |  |  |  |  |
| [Textualize/textual](https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/README.md) | pass |  |  |  |  |
| [astanin/python-tabulate](https://github.com/astanin/python-tabulate/blob/268615a5c27dc40e5c22454c07b44d5c50410da0/README.md) | defect | 874 | other | `print(tabulate(table, headers, tablefmt="plain"))` |  |
| [borntyping/python-colorlog](https://github.com/borntyping/python-colorlog/blob/868b53d31d3a0d7bfd1d96585dfba4627009073f/README.md) | defect | 181 | incomplete-example | `logging.config.dictConfig({` |  |
| [cool-RR/PySnooper](https://github.com/cool-RR/PySnooper/blob/4be5c156ffc3315011c42ba521c4d8487052d289/README.md) | pass |  |  |  |  |
| [encode/httpx](https://github.com/encode/httpx/blob/e347fb5e93b91f7cf63a575f595f33db8d90fe20/README.md) | pass |  |  |  |  |
| [fastapi/fastapi](https://github.com/fastapi/fastapi/blob/1144dfe85ab9b97d902588e1da50099c620b9a8a/README.md) | blocked | 152 | no-install-step | `from fastapi import FastAPI` |  |
| [fastapi/typer](https://github.com/fastapi/typer/blob/22c3b597b15ea3d154108adaff709ac3de299fcb/README.md) | blocked | 83 | no-install-step | `typer main.py run` |  |
| [google/python-fire](https://github.com/google/python-fire/blob/716bbc23d7eca949fdb682172283c8d18f742cb6/README.md) | defect | 48 | missing-file | `python hello.py  # Hello World!` | 48, 49, 50, 71, 72 |
| [gruns/icecream](https://github.com/gruns/icecream/blob/35afb74368ec2e4b1479b44df7cd36aacff3c4b1/README.md) | pass |  |  |  |  |
| [httpie/cli](https://github.com/httpie/cli/blob/5b604c37c6c67e18e7c3e9aee6c88a8c22b98345/README.md) | blocked | 77 | no-install-step | `https httpie.io/hello` |  |
| [hynek/structlog](https://github.com/hynek/structlog/blob/3403c4e52671e1945ba2cd354f5b69589c17ef38/README.md) | nothing run |  |  |  |  |
| [kennethreitz/records](https://github.com/kennethreitz/records/blob/ea4273695cee6da42edf1cb294d1f2a4505470fc/README.md) | blocked | 23 | no-install-step | `import records` |  |
| [mahmoud/boltons](https://github.com/mahmoud/boltons/blob/d31d821d56c8f7756af9c30a864077f2e5855321/README.md) | pass |  |  |  |  |
| [mkdocs/mkdocs](https://github.com/mkdocs/mkdocs/blob/2862536793b3c67d9d83c33e0dd6d50a791928f8/README.md) | nothing run |  |  |  |  |
| [nvbn/thefuck](https://github.com/nvbn/thefuck/blob/c7e7e1d884d3bb241ea6448f72a989434c2a35ec/README.md) | defect | 171 | missing-dependency | `fuck --yeah` |  |
| [pallets/click](https://github.com/pallets/click/blob/433aba86a63681012bf7173a8881d3aca0ecc9e8/README.md) | blocked | 24 | no-install-step | `import click` | 39 |
| [pallets/flask](https://github.com/pallets/flask/blob/49943b5a94413a530761350f04e896f76e8d620e/README.md) | blocked | 24 | no-install-step | `# save this as app.py` |  |
| [pallets/jinja](https://github.com/pallets/jinja/blob/b09c8735acaa4c2672efd24a254c417c161c0ded/README.md) | nothing run |  |  |  |  |
| [prettytable/prettytable](https://github.com/prettytable/prettytable/blob/a2aae1c13d5656de947f4ee9b8c7a8200e532861/README.md) | defect | 105 | other | `table.add_column("City name", ["Adelaide", "Brisbane", "Darw` |  |
| [psf/black](https://github.com/psf/black/blob/4f532033590f2d116c921e9572df98036193ff19/README.md) | pass |  |  |  |  |
| [psf/requests](https://github.com/psf/requests/blob/76dfda3dbbe33933fa68700320ad889a3b97aa6a/README.md) | pass |  |  |  |  |
| [pydantic/pydantic](https://github.com/pydantic/pydantic/blob/836193d58ead4c01554beb88d287f39b289841b8/README.md) | pass |  |  |  |  |
| [python-attrs/attrs](https://github.com/python-attrs/attrs/blob/bc28ba9b990378ae74de9243aba5adcad562f9f7/README.md) | blocked | 66 | no-install-step | `from attrs import asdict, define, make_class, Factory` |  |
| [python-humanize/humanize](https://github.com/python-humanize/humanize/blob/5455ef847853c62582bcb03092e85b042ab45ad8/README.md) | pass |  |  |  |  |
| [python-poetry/tomlkit](https://github.com/python-poetry/tomlkit/blob/3cbff92ce475dbf130bfd15ca4bb5609fac9d70d/README.md) | pass |  |  |  |  |
| [simonw/datasette](https://github.com/simonw/datasette/blob/fa8ff0888421c6a68da33ac223072d0afbbc7462/README.md) | pass |  |  |  |  |
| [simonw/sqlite-utils](https://github.com/simonw/sqlite-utils/blob/ede1f8ff4d8b0c3de3559bebe92ee57c2d2bc564/README.md) | defect | 40 | missing-file | `sqlite-utils memory dogs.csv "select * from t"` |  |
| [sqlfluff/sqlfluff](https://github.com/sqlfluff/sqlfluff/blob/7e613892f1001c4ce4943b4fb009180a237b13e3/README.md) | defect | 111 | other | `sqlfluff lint test.sql --dialect ansi` |  |
| [theskumar/python-dotenv](https://github.com/theskumar/python-dotenv/blob/4fbc6ff07215367ece731006855e732d1405992c/README.md) | pass |  |  |  |  |
| [tiangolo/sqlmodel](https://github.com/tiangolo/sqlmodel/blob/6fdfe76eaa1b10e796f6f02dd9ed66bf53da6826/README.md) | blocked | 107 | no-install-step | `from sqlmodel import Field, SQLModel` |  |
| [tmbo/questionary](https://github.com/tmbo/questionary/blob/5a68c2d3e1d4ed01b9692b487349be66014db65f/README.md) | blocked | 85 | needs-input | `import questionary` |  |
| [un33k/python-slugify](https://github.com/un33k/python-slugify/blob/1993bc32d58d5ef1d4dcd3aaf740369c9671cdb2/README.md) | pass |  |  |  |  |

| Verdict | Projects |
| --- | --- |
| pass | 14 |
| blocked | 9 |
| defect | 8 |
| nothing run | 3 |

| Cause of reported defects | Projects |
| --- | --- |
| other | 3 |
| missing-file | 2 |
| syntax | 1 |
| incomplete-example | 1 |
| missing-dependency | 1 |
