# -*- coding: utf-8 -*-
"""Codex 默认模型闸门：调用 Codex CLI 生图前，强制确认默认模型是 gpt-6-luna。

2026-12-02 用户授权：不是 gpt-6-luna 时，直接把这个默认模型改回 gpt-6-luna 后再生图，
不再停下来问、也不再要求 --confirm-model 放行。

边界（不要放宽）：
- 只改 config.toml 顶层（第一个 [ 段之前）的 model 一行，其余字节、缩进、换行风格、BOM 原样保留；
- 改动前必须备份为 config.toml.bak-<YYYYMMDD-HHMM>-before-luna；
- 写回后重新读一遍校验，读回不是 gpt-6-luna 就抛错，由调用方停止生图；
- 始终不向 codex 传 --model / -m / profile，也不改 model_reasoning_effort 等其他字段。

起因：2026-12-02 发现默认模型漂到 gpt-6.2-sol，05:29–05:52 一批 23 张图用 sol 跑，
20 分钟内打满用量额度，C-s18 起的 6 张没出。luna 是低消耗型号，这个闸门就是为此设的。

命令行自查：python <skill>/scripts/codex_model.py [--no-fix]
"""
import os
import re
import shutil
import time
from pathlib import Path

EXPECTED_MODEL = 'gpt-6-luna'

_MODEL_LINE = re.compile(r'(?m)^(\s*model\s*=\s*")[^"]*(")')


class ModelGateError(RuntimeError):
    """模型闸门无法满足时抛出：调用方必须停止生图并如实报告。"""


def config_path():
    return Path(os.environ.get('CODEX_HOME') or (Path.home() / '.codex')) / 'config.toml'


def read_default_model(cfg=None):
    """读 config.toml 顶层 model（第一个 [ 段之前）；读不到返回 None。只读，不改。"""
    cfg = Path(cfg) if cfg else config_path()
    try:
        for line in cfg.read_text(encoding='utf-8-sig').splitlines():
            if line.lstrip().startswith('['):
                break
            m = re.match(r'\s*model\s*=\s*"([^"]+)"', line)
            if m:
                return m.group(1)
    except OSError:
        return None
    return None


def _rewrite(text, model):
    """只替换顶层第一个 model = "..."，其余原样。顶层没有该行时插到最前面。"""
    lines = text.splitlines(keepends=True)
    cut = len(lines)
    for i, line in enumerate(lines):
        if line.lstrip().startswith('['):
            cut = i
            break
    top, rest = ''.join(lines[:cut]), ''.join(lines[cut:])
    new_top, n = _MODEL_LINE.subn(lambda m: m.group(1) + model + m.group(2), top, count=1)
    if n == 0:
        new_top = 'model = "%s"\n' % model + top
    return new_top + rest


def _backup_path(cfg):
    stem = 'config.toml.bak-%s-before-luna' % time.strftime('%Y%m%d-%H%M')
    path = cfg.with_name(stem)
    n = 2
    while path.exists():
        path = cfg.with_name('%s-%d' % (stem, n))
        n += 1
    return path


def ensure_default_model(project=None, apply=True):
    """确保默认模型是 gpt-6-luna；不是则自动改回并返回记录。

    返回 dict：expected / before / after / action(ok|fixed) / backup / config。
    apply=False 时只检查，不符就抛 ModelGateError。
    失败一律抛 ModelGateError——不允许带着未知模型生图。
    """
    cfg = config_path()
    before = read_default_model(cfg)
    info = {'expected': EXPECTED_MODEL, 'before': before, 'after': before,
            'action': 'ok', 'backup': None, 'config': str(cfg)}
    if before == EXPECTED_MODEL:
        return info
    if not apply:
        raise ModelGateError(
            'Codex 默认模型是 %s，不是 %s（config.toml：%s）。已按 --no-fix-model 只检查不修改，'
            '本次不生图。' % (before or '读不到', EXPECTED_MODEL, cfg))
    if before is None and not cfg.exists():
        raise ModelGateError('找不到 %s，无法判定默认模型，不生图。' % cfg)

    raw = cfg.read_bytes()
    bom = raw.startswith(b'\xef\xbb\xbf')
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise ModelGateError('config.toml 不是 UTF-8，无法安全改写（%s）；不生图。' % exc)
    new_text = _rewrite(text, EXPECTED_MODEL)
    backup = _backup_path(cfg)
    try:
        shutil.copyfile(cfg, backup)
        data = new_text.encode('utf-8')
        if bom:
            data = b'\xef\xbb\xbf' + data
        cfg.write_bytes(data)
    except OSError as exc:
        raise ModelGateError('改写 %s 失败（%s）；不生图。' % (cfg, exc))
    after = read_default_model(cfg)
    if after != EXPECTED_MODEL:
        raise ModelGateError('改写后读回仍是 %s，模型闸门未生效；不生图（备份：%s）。' % (after, backup))
    info.update({'after': after, 'action': 'fixed', 'backup': str(backup)})
    return info


def report(info):
    """给用户看的一行说明，调用方打印到输出并写入生图日志。"""
    if not info:
        return ''
    if info.get('action') == 'fixed':
        return ('Codex 默认模型不是 %s（原为 %s），已按用户授权改回 %s 再生图；原配置备份：%s'
                % (info['expected'], info.get('before'), info['after'], info.get('backup')))
    return 'Codex 默认模型已是 %s，直接生图。' % info.get('after')


def main():
    import argparse
    ap = argparse.ArgumentParser(description='检查/校正 Codex 默认生图模型为 gpt-6-luna')
    ap.add_argument('--no-fix', action='store_true', help='只检查，不符就报错退出，不修改 config.toml')
    a = ap.parse_args()
    try:
        info = ensure_default_model(apply=not a.no_fix)
    except ModelGateError as exc:
        print('停止：' + str(exc))
        return 2
    print(report(info) + '（%s）' % info['config'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
