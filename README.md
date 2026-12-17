# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/roaddust2/helpdeskgram-bot/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                            |    Stmts |     Miss |   Cover |   Missing |
|-------------------------------- | -------: | -------: | ------: | --------: |
| app/\_\_init\_\_.py             |        0 |        0 |    100% |           |
| app/api/\_\_init\_\_.py         |        0 |        0 |    100% |           |
| app/api/jira\_rest\_api.py      |      108 |        2 |     98% |   106-107 |
| app/api/jira\_route\_handler.py |       40 |        0 |    100% |           |
| app/db.py                       |       83 |        0 |    100% |           |
| app/handlers/\_\_init\_\_.py    |        0 |        0 |    100% |           |
| app/handlers/commands.py        |       53 |        0 |    100% |           |
| app/handlers/create\_issue.py   |      161 |        4 |     98% |81-82, 301, 309 |
| app/keyboards/\_\_init\_\_.py   |        0 |        0 |    100% |           |
| app/keyboards/default.py        |       32 |        0 |    100% |           |
| app/main.py                     |       51 |        9 |     82% |40, 91-106 |
| app/utils.py                    |        2 |        0 |    100% |           |
| settings.py                     |       29 |        0 |    100% |           |
| **TOTAL**                       |  **559** |   **15** | **97%** |           |


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/roaddust2/helpdeskgram-bot/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/roaddust2/helpdeskgram-bot/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/roaddust2/helpdeskgram-bot/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/roaddust2/helpdeskgram-bot/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2Froaddust2%2Fhelpdeskgram-bot%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/roaddust2/helpdeskgram-bot/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.