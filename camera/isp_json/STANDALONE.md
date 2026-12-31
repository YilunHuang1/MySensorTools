# 单文件夹使用

复制本文件夹即可使用；如含 `sensor_tools` 子目录，也要一起复制。
在本文件夹内执行：

```bash
python3 -m pip install -r requirements.txt
python3 compare_json.py old.json new.json
```

不需要安装 MySensorTools 项目，不需要复制仓库根目录或生成部署包。
Python 版本要求 3.10+。输入数据路径由命令参数指定；数据不会随工具复制。

`--summary` 只显示增删改总数。`--limit 10` 列出前十处差异并保留全量计数。数组按下标对比，布尔开关与数值 0、1 分开处理。输入需为两个顶层 JSON 对象。正常完成比较时退出码为 0，文件打不开或内容无效时为 1。
