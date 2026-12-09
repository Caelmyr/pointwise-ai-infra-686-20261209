# 双料道样球顺序取样

在项目目录运行 `python3 -m beadrail < sample_data/normal.jsonl`。输入是一行一条 UTF-8 JSON，请求完成时返回业务回复。终端会接收物理印记卷、签取样票，并读回已实际取用的原球和剩下的道头。`python3 -m unittest discover -v` 跑项目测试。

样例先送三张卷的实卡，再从左右料道取 `A1,B2,C3`，查实际封盒原件。参考标样卷独立保管，里头的标记本身不会作为被取走的样球。

- [取样及纸带协议](docs/PROTOCOL.md)
- [值班操作](docs/OPERATIONS.md)
- [工程划分](docs/PROJECT-DESIGN.md)
