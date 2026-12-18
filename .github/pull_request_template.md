## 变更内容

<!-- 改了什么、为什么改；关联 Issue / DEF 编号 -->

-

## 验证证据

- [ ] 本地 `pytest -q` 通过
- [ ] 新增/修改用例已同步 `docs/test-matrix.md`
- [ ] 新发现的服务端缺陷已登记 DEF 编号并加 strict xfail
- [ ] `ruff check .`、`ruff format --check .`、`mypy api utils` 通过
- [ ] `python scripts/stats.py --total-endpoints 8 --check` 通过
- [ ] 无 token、密码、Cookie 等敏感信息进入仓库

## CI

<!-- Actions 运行链接；如失败，说明失败原因或已知 flake -->