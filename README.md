# 刻度卷复核盒

采集端可用 `clbox.equipment.encode(format, count, readings)` 生成线路卷的字节片。每次读数是 `(signed_value, delta)`。CL1 使用计数值，CL2 可逐样选择 `delta`。

## 线路卷

头部为 12 字节。前四字节为 ASCII `CL1!` 或 `CL2!`，随后为小端无符号 32 位样点数及同宽的保留字，保留字须为零。CL1 正文为小端有符号 16 位原计数。CL2 正文从最低有效位起连续打包 17 位字段，先是一位模式，再是低位在先的 16 位字。模式为 0 时是原计数的位图，为 1 时是该位图与前一计数位图的按位异或，卷首前样为零。最后一字节未用的高位须为零。尾部四字节是头部与正文的标准 CRC-32，按小端无符号整数存放。CRC 后须结束本卷。

## 收卷与复核

- `from clbox import Box, Rejected`。每盒同时挂一卷。`Box.receive(fragments)` 消费一次性可迭代对象，片为非空 `bytes`，不得超过 65,536 字节，以迭代结束标示卷边界。还在收卷时 `current` 为空。验收返回带 `number`、`format`、`count`、`wire_size` 的回执，此时 `current` 为该回执。拒收抛出 `Rejected`，带 `code` 和零起线路 `offset`，此时无挂卷且可接着收下一卷。已有挂卷时先调用 `eject()` 再收下一卷。
- `Box.samples(number, first, count)` 返回 `raw`、`peak_to_peak`、`pages`。峰峰值为本窗有符号计数的最大值减最小值，空窗返回空字节和 `None`。`Box.wire(number, offset, count)` 返回 `data` 和 `pages`。两种坐标均从零开始，允许在边界做零长度读。越界或超限报 `ValueError`，未挂载卷号报 `KeyError`。
- `capacity` 和 `used` 以字节计。介质模拟固定容量的页设备，查询时通过页入口计数，测试会独立统计实际调用。源端断开后无需持有供料对象。盒内工作缓冲含接收分片与交付前的结果。满卷核验从已分配固定介质和调用方底稿后起算，用 Python 跟踪分配峰值观测各次调用的新增分配。随卷读回所需的载荷与索引占介质额度。

## 根目录运行入口

`.pointwise-runtime.json` 登记运行入口，当前配置无需安装依赖。`python3 -B check.py demo` 送入一卷坏校验件后续收好卷，回查样点和线路原件。`python3 -B check.py verify` 执行完整回归，包括不同合法编码的同值卷及断开供料后的满卷冷读。`python3 -B check.py normal` 检查 CL1、空窗、分片和拒收续收，`python3 -B check.py incident` 单独运行本次卷尾与原件对照。
