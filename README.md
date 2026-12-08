# KPMG Practicum Financial Explorer

The live Financial Explorer, Agent API, RAG and GraphRAG runtime source are included. Start with the offline smoke mode to verify the UI and API. Use retrieval-only or Full mode once the data owners grant access.

## 快速开始 · macOS / Windows

1. macOS 使用终端。Windows 使用 WSL 2 Ubuntu，在 Linux 家目录中解压或克隆项目，并在 WSL 终端执行下列命令。Full 模式的账本使用 POSIX 文件锁。
2. 安装 Python 3.14（本次验证使用 3.14.7），在本目录运行以下命令。首次安装依赖需要访问获准使用的 Python 包源。
3. 访问 [Explorer](http://127.0.0.1:8793/explorer)。Smoke 模式用原有的样例检索器检查界面与 API。样例结果不代表真实财报。用 Ctrl+C 停止服务。

## Quick start · macOS / Windows

1. Use Terminal on macOS. On Windows, use WSL 2 Ubuntu and extract or clone into your Linux home directory. Run the commands below in the WSL terminal. The Full-mode ledger uses POSIX file locking.
2. Install Python 3.14 (tested with 3.14.7) and run these commands from this directory. The initial install requires access to an approved Python package index.
3. Open [Explorer](http://127.0.0.1:8793/explorer). Smoke mode exercises the UI and API with the existing fixture retriever. Fixture results are illustrative. Press Ctrl+C to stop.

```sh
python3.14 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-smoke.txt
python -m pip check
python launch.py smoke --check
python launch.py smoke
```

For a fixture result, ask “What was Microsoft's revenue in fiscal Q3 2026?” / 样例查询可试这道微软营收题。

Use [Health](http://127.0.0.1:8793/health) to check startup. If 8793 is occupied, pass `--port 8794` and use that port in the browser. Ports 8791 and 8778 are reserved for the existing demos. The requirements pin the observed direct runtime versions. The installer resolves transitive dependencies for the local OS and architecture. Availability of matching binary wheels and WSL startup have yet to be verified.

## 真实检索 · Retrieval only

向 RAG、GraphRAG 和数据团队的资源负责人申请以下资源。使用他们授权的私有交付渠道，并要求确认版本和校验值。收到材料后，复制配置模板到项目外的私有目录，填上资源路径。检索模式关闭两个模型阶段，只提供证据。若暂未获得资源，仍可运行 Smoke 模式。

Ask the RAG, GraphRAG and data owners to grant individual access and supply these resources through their approved private channels. Ask them to confirm versions and checksums. No shared download or credential link has been confirmed. Copy `demo.config.example.json` into a private directory outside the checkout. Paths are relative to the configuration file, or may be absolute.

| Settings | Ask the owner for |
| --- | --- |
| `RAG_CHROMA_DIR` | An approved local working copy of the persisted Full233 HNSW Chroma index, version `3abed1490b13`, including `meta.json` and `chroma.sqlite3`. Chroma can maintain local metadata, so point it at your own working copy. |
| `HF_HOME` | The approved local embedding cache matching the index metadata, including the snapshot of `BAAI/bge-small-en-v1.5`. The launcher uses offline embeddings. |
| `MSFT_FACT_DB_PATH` | The approved corpus fact DuckDB file. The structured runtime opens it read-only. |
| `NEO4J_URI`, `NEO4J_DATABASE`, `NEO4J_USERNAME`, `NEO4J_PASSWORD` | TLS-verifying `neo4j+s://` or `bolt+s://` access to the existing corpus with an individual read-only role and the existing graph indexes. |

```sh
python -m pip install -r requirements-live.txt
python -m pip check
python launch.py retrieval --config "$HOME/.kpmg/demo.private.json" --check
python launch.py retrieval --config "$HOME/.kpmg/demo.private.json"
```

The setup check validates imports and local paths/metadata. The subsequent launch uses the approved data and graph. Both model stages are disabled in retrieval mode. Private retrieval traces stay beside your working index in `private-rag-logs`.

## Full mode · 获批后启用生成

Full 模式需另行向项目负责人申请个人模型凭据和额度。将个人批准额度填入 `APPROVED_USD_CAP`（此发布包最多 0.10 美元），并将 `KPMG_FULL_LEDGER_PATH` 指向自己的私有持久账本。重启必须继续使用同一个账本。如已产生费用，沿用已有账本或向负责人取得核对后的账本，再启动。

Obtain individual approval for the project credential and budget before using Full mode. Set `APPROVED_USD_CAP` to your allocated USD amount, up to **USD 0.10 per user** for this package. Reuse your persistent personal ledger across restarts. Keep the ledger and usage files private and outside the checkout. If any spend is already accounted for, reuse the existing ledger or obtain a reconciled ledger from the project owner. The owner allocates budgets against the aggregate project ceiling. The local monetary guard uses the pinned meter's estimates and reserves spend before each request. The original 20-call per-process guard also applies.

For a newly approved user confirmed to have zero prior spend, create the private parent directory and initialize their ledger once:

```sh
python launch.py full --config "$HOME/.kpmg/demo.private.json" --authorized --init-ledger
```

Load your approved `OPENAI_API_KEY` into the terminal process through the approved credential channel. Then run:

```sh
python launch.py full --config "$HOME/.kpmg/demo.private.json" --check
python launch.py full --config "$HOME/.kpmg/demo.private.json" --authorized
```

Full mode uses the pinned US model endpoint and `gpt-5-mini` for query understanding and answer generation. Every submission can incur charges. The frozen numerical and citation validation still controls whether an answer can be shown. Switch back to the retrieval command for evidence-only use.

## 演示问题 · Demo questions

| Preset | What to look for with approved data |
| --- | --- |
| Apple FY2024 net sales | “What was Apple's total net sales in fiscal year 2024?” Reference result is $391,035 million. Verify the linked SEC filing. |
| McKesson AI risk | “When did McKesson first list artificial intelligence as a risk, and how has its disclosure evolved over time?” Check evidence and open the risk dashboard when available. |
| Peer risk, optional | “Compare primary risk themes for Microsoft and Apple in FY2025.” This preset previously had an intermittent backend failure. A chart needs a complete, cited aggregate from the active request. |

## Source pins and verification

- Agent and live Explorer `b279cc3cf924fa7373b8b2be9e16ca35c4177c23`. The included API, Agent runtime, UI and budget meter come from this commit.
- RAG `68c891320b929a7ffd774dd645f1439cfacad71a`. [RAG source](https://github.com/Rachel-xs/KPMG_RAG/tree/68c891320b929a7ffd774dd645f1439cfacad71a)
- GraphRAG `2393729c30056454d39bea7ebe4e07bfc43a7186`. [GraphRAG source](https://github.com/ZiyiClaudiaWang/KPMG-GraphRAG/tree/2393729c30056454d39bea7ebe4e07bfc43a7186)
- The Explorer adapts work from the Columbia QMSS × KPMG Practicum Business Use Cases & UI team. [Financial Explorer v4 source](https://github.com/rz2833/Data-Practicum-Business-and-UI/blob/accf330926d9db675c3fd00629c54fc09059521d/financial-explorer-source-v4.ipynb)

This handoff contains runtime source and setup files. Obtain credentials, indexes, databases and the local embedding cache separately. No existing ledgers, evaluation archives or private traces are distributed. Offline verification used the existing pinned macOS dependencies in a clean ZIP extraction. Live retrieval, Full-mode service startup, a fresh dependency install and WSL are pending verification for this package.

## Calculator safety gate

This conditional demo includes a safety fix that disables deterministic YoY growth calculations. Affected questions retain verified filing excerpts when available. The demo withholds a generated or calculated answer for those requests. The existing verified two-company difference is unchanged.

The isolated live Full-mode gate passed 8/8 at Agent `9b2906785a6b7ba77b7b39a66de9e1ae8418e339`. Apple net sales and the live McKesson display passed. The six growth controls withheld the numerical answer, including one formerly supported YoY question. The final demo keeps Microsoft–Apple peer risk optional. These targeted safety controls do not establish improved overall accuracy.
