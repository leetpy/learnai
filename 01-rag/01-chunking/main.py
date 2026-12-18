import re
from typing import List, Dict
import tiktoken

_ENC = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    return len(_ENC.encode(text))


# ---------- 1. 基础切分工具 ----------
def split_by_headings(text: str) -> List[Dict]:
    """按 Markdown 标题切分，返回 [{title, content}]"""
    pattern = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(text))
    if not matches:
        return [{"title": "", "content": text}]

    sections = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end].strip()
        if content:
            sections.append({"title": m.group(2).strip(), "content": content})
    return sections

def split_by_paragraphs(text: str) -> List[str]:
    """按空行切段落"""
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def split_by_sentences(text: str) -> List[str]:
    """按中英文句末标点切句子（简化版，够用）"""
    parts = re.split(r"(?<=[。！？.!?])\s*", text)
    return [s.strip() for s in parts if s.strip()]


# ---------- 2. 递归分块核心 ----------
def chunk_text(
    text: str,
    max_tokens: int = 512,
    overlap_tokens: int = 0,
    use_heading: bool = True,
) -> List[Dict]:
    """
    递归分块：
    - 先用标题切大节
    - 节内按段落累积，超过 max_tokens 就切
    - 段落仍超限则退到句子，句子仍超限则硬切
    - overlap_tokens > 0 时，相邻块之间保留尾部重叠
    """
    chunks: List[Dict] = []

    sections = split_by_headings(text) if use_heading else [{"title": "", "content": text}]

    for sec in sections:
        title = sec["title"]
        paragraphs = split_by_paragraphs(sec["content"])

        buffer: List[str] = []
        buffer_tokens = 0

        def flush():
            nonlocal buffer, buffer_tokens
            if not buffer:
                return
            body = "\n\n".join(buffer).strip()
            # 可选：把标题作为前缀附在块首，保留上下文
            prefix = f"【{title}】\n" if title else ""
            chunks.append({"title": title, "content": prefix + body})
            # 处理重叠：保留尾部若干 token 作为下一块的开头
            if overlap_tokens > 0:
                tail_text = body
                while count_tokens(tail_text) > overlap_tokens and len(tail_text) > 1:
                    tail_text = tail_text[len(tail_text) // 4:]
                buffer = [tail_text] if tail_text.strip() else []
                buffer_tokens = count_tokens(tail_text) if buffer else 0
            else:
                buffer = []
                buffer_tokens = 0

        for para in paragraphs:
            para_tokens = count_tokens(para)

            # 段落本身超限：先 flush 当前缓冲，再把段落拆成句子
            if para_tokens > max_tokens:
                flush()
                sentences = split_by_sentences(para)
                for sent in sentences:
                    sent_tokens = count_tokens(sent)
                    if sent_tokens > max_tokens:
                        # 句子仍超限：按字符硬切
                        flush()
                        step = max_tokens * 4  # 近似字符数
                        for i in range(0, len(sent), step):
                            piece = sent[i:i + step]
                            prefix = f"【{title}】\n" if title else ""
                            chunks.append({"title": title, "content": prefix + piece})
                    else:
                        if buffer_tokens + sent_tokens > max_tokens:
                            flush()
                        buffer.append(sent)
                        buffer_tokens += sent_tokens
                flush()
                continue

            # 正常段落：尝试加入当前缓冲
            if buffer_tokens + para_tokens > max_tokens:
                flush()
            buffer.append(para)
            buffer_tokens += para_tokens

        flush()

    return chunks


# ---------- 3. 验证：打印块的大小分布 ----------
def report(chunks: List[Dict]):
    sizes = [count_tokens(c["content"]) for c in chunks]
    print(f"总块数: {len(chunks)}")
    if sizes:
        print(f"token 数: min={min(sizes)}, max={max(sizes)}, avg={sum(sizes)/len(sizes):.1f}")
    for i, c in enumerate(chunks[:5]):
        preview = c["content"][:80].replace("\n", " ")
        print(f"  [{i}] title={c['title']!r} tokens={count_tokens(c['content'])} | {preview}...")


# ---------- 4. 示例 ----------
if __name__ == "__main__":
    sample = """
# 员工手册

## 考勤制度
员工应在每个工作日 9:00 前打卡。迟到超过 30 分钟视为旷工半天。
因交通管制等不可抗力导致的迟到，需在当日内向直属主管报备。

## 请假流程
年假需提前 3 个工作日提交申请，经直属主管审批后生效。
病假需提供二级以上医院出具的诊断证明。紧急情况可先电话报备，事后补交材料。

## 信息安全
禁止将公司内部文档上传至未经批准的外部网盘或 AI 工具。
违反者将依据《信息安全管理办法》第 12 条处理。
"""

    chunks = chunk_text(sample, max_tokens=80, overlap_tokens=0)
    report(chunks)
    print("\n--- 全部块内容 ---")
    for i, c in enumerate(chunks):
        print(f"\n[{i}] 【{c['title']}】\n{c['content']}")