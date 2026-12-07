"""CLI điều phối bộ thực nghiệm kiểm thử & chứng minh khoa học (Mục 5.1 & 5.2).

Cách chạy (từ thư mục `ai-service/`):
    python -m scripts.scientific_eval.run_eval prepare
    python -m scripts.scientific_eval.run_eval retrieval --course CNPM --top-k 5
    python -m scripts.scientific_eval.run_eval chunk-ablation --course CNPM --sample-size 30
    python -m scripts.scientific_eval.run_eval grading --sheet data/eval/grading_sheet_for_lecturer.xlsx
    python -m scripts.scientific_eval.run_eval report
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Đảm bảo import được `app.*` và `scripts.*` khi chạy trực tiếp
AI_SERVICE_ROOT = Path(__file__).resolve().parents[2]
if str(AI_SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_SERVICE_ROOT))

from scripts.scientific_eval.dataset import (
    export_grading_sheet,
    load_graded_sheet,
    load_questions_file,
    save_benchmark_json,
)
from scripts.scientific_eval.experiments import (
    run_chunk_size_ablation,
    run_grading_evaluation,
    run_retrieval_mode_comparison,
)
from scripts.scientific_eval.reporting import generate_markdown_report, load_json_if_exists

DEFAULT_INPUT_CSV = AI_SERVICE_ROOT / "data" / "eval" / "cnpm_questions_52.csv"
DEFAULT_BENCHMARK_JSON = AI_SERVICE_ROOT / "data" / "eval" / "benchmark_52.json"
DEFAULT_GRADING_SHEET = AI_SERVICE_ROOT / "data" / "eval" / "grading_sheet_for_lecturer.xlsx"
DEFAULT_RESULTS_DIR = AI_SERVICE_ROOT / "data" / "eval_results"


def _load_or_prepare_items(input_path: Path, benchmark_json: Path) -> list[dict]:
    if benchmark_json.exists():
        data = json.loads(benchmark_json.read_text(encoding="utf-8"))
        return list(data.get("items") or [])
    items = load_questions_file(input_path)
    save_benchmark_json(items, benchmark_json)
    return items


def cmd_prepare(args: argparse.Namespace) -> None:
    input_path = Path(args.input)
    items = load_questions_file(input_path)
    out_json = save_benchmark_json(items, Path(args.output_json))
    out_xlsx = export_grading_sheet(
        items,
        Path(args.output_sheet),
        sample_size=args.grading_sample_size,
        seed=args.seed,
    )
    print(f"[PREPARE] Đã chuẩn hóa {len(items)} câu hỏi -> {out_json}")
    print(f"[PREPARE] Đã xuất bảng chấm mẫu ({min(args.grading_sample_size, len(items))} câu) cho Giảng viên -> {out_xlsx}")
    print("[PREPARE] Hãy mở file Excel và điền cột 'lecturer_score' (0-10) trước khi chạy lệnh 'grading'.")


def cmd_retrieval(args: argparse.Namespace) -> None:
    items = _load_or_prepare_items(Path(args.input), Path(args.benchmark_json))
    result = run_retrieval_mode_comparison(
        items=items,
        course_id=args.course,
        top_k=args.top_k,
        judge_mode=args.judge_mode,
        sample_size=args.sample_size,
        llm_model=args.llm_model,
    )
    out_dir = Path(args.results_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "retrieval_comparison.json"
    out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[RETRIEVAL] Đã lưu kết quả -> {out_file}")


def cmd_chunk_ablation(args: argparse.Namespace) -> None:
    items = _load_or_prepare_items(Path(args.input), Path(args.benchmark_json))
    graded_records = None
    if args.graded_sheet and Path(args.graded_sheet).exists():
        graded_records = load_graded_sheet(Path(args.graded_sheet))
        print(f"[CHUNK ABLATION] Tìm thấy {len(graded_records)} câu đã có điểm giảng viên để tính MAE theo chunk_size.")

    sizes = tuple(int(x.strip()) for x in args.chunk_sizes.split(",") if x.strip())
    result = run_chunk_size_ablation(
        items=items,
        course_id=args.course,
        chunk_sizes_tokens=sizes,
        overlap_ratio=args.overlap_ratio,
        sample_size=args.sample_size,
        top_k=args.top_k,
        graded_records=graded_records,
        judge_mode=args.judge_mode,
        llm_model=args.llm_model,
    )
    out_dir = Path(args.results_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "chunk_ablation.json"
    out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[CHUNK ABLATION] Đã lưu kết quả -> {out_file}")


def cmd_grading(args: argparse.Namespace) -> None:
    sheet_path = Path(args.sheet)
    graded_records = load_graded_sheet(sheet_path)
    if len(graded_records) < 2:
        raise SystemExit(
            f"[GRADING] File {sheet_path} mới có {len(graded_records)} dòng hợp lệ ở cột 'lecturer_score'. "
            "Vui lòng điền ít nhất 2 dòng điểm giảng viên (khuyến nghị 25-30 câu) trước khi chạy."
        )
    result = run_grading_evaluation(
        graded_records=graded_records,
        course_id=args.course,
        llm_model=args.llm_model,
        use_rag=not args.no_rag,
        rag_top_k=args.top_k,
        sleep_between_calls=args.sleep,
    )
    out_dir = Path(args.results_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "grading_alignment.json"
    out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[GRADING] Đã lưu kết quả -> {out_file}")
    print(f"[GRADING] Tóm tắt: {json.dumps(result['summary'], ensure_ascii=False)}")


def cmd_report(args: argparse.Namespace) -> None:
    out_dir = Path(args.results_dir)
    retrieval_data = load_json_if_exists(out_dir / "retrieval_comparison.json")
    chunk_data = load_json_if_exists(out_dir / "chunk_ablation.json")
    grading_data = load_json_if_exists(out_dir / "grading_alignment.json")
    benchmark_data = load_json_if_exists(Path(args.benchmark_json))
    benchmark_items = list((benchmark_data or {}).get("items") or [])
    report_path = generate_markdown_report(
        output_dir=out_dir,
        retrieval_data=retrieval_data,
        chunk_data=chunk_data,
        grading_data=grading_data,
        benchmark_items=benchmark_items or None,
    )
    print(f"[REPORT] Đã xuất báo cáo & biểu đồ -> {report_path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Bộ khung kiểm thử & chứng minh khoa học RAG + Grading (Mục 5.1 & 5.2)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_prep = sub.add_parser("prepare", help="Chuẩn hóa bộ câu hỏi CSV/Excel và xuất bảng chấm mẫu cho Giảng viên")
    p_prep.add_argument("--input", default=str(DEFAULT_INPUT_CSV))
    p_prep.add_argument("--output-json", default=str(DEFAULT_BENCHMARK_JSON))
    p_prep.add_argument("--output-sheet", default=str(DEFAULT_GRADING_SHEET))
    p_prep.add_argument("--grading-sample-size", type=int, default=30)
    p_prep.add_argument("--seed", type=int, default=42)
    p_prep.set_defaults(func=cmd_prepare)

    p_ret = sub.add_parser("retrieval", help="Thực nghiệm 5.1.A: Dense vs BM25 vs Hybrid (RRF) với giám khảo độc lập")
    p_ret.add_argument("--input", default=str(DEFAULT_INPUT_CSV))
    p_ret.add_argument("--benchmark-json", default=str(DEFAULT_BENCHMARK_JSON))
    p_ret.add_argument("--course", default="CNPM")
    p_ret.add_argument("--top-k", type=int, default=5)
    p_ret.add_argument("--judge-mode", choices=["llm", "cross-encoder"], default="llm", help="Giám khảo độc lập: 'llm' (Gemini, mặc định) hoặc 'cross-encoder' (bge-m3 offline)")
    p_ret.add_argument("--sample-size", type=int, default=None, help="Số câu hỏi mẫu phân tầng (để trống = chạy đủ 52 câu)")
    p_ret.add_argument("--llm-model", default=None)
    p_ret.add_argument("--results-dir", default=str(DEFAULT_RESULTS_DIR))
    p_ret.set_defaults(func=cmd_retrieval)

    p_chunk = sub.add_parser("chunk-ablation", help="Thực nghiệm 5.2: Grid Search chunk_size (256/512/768/1024 tokens, overlap 15%)")
    p_chunk.add_argument("--input", default=str(DEFAULT_INPUT_CSV))
    p_chunk.add_argument("--benchmark-json", default=str(DEFAULT_BENCHMARK_JSON))
    p_chunk.add_argument("--course", default="CNPM")
    p_chunk.add_argument("--chunk-sizes", default="256,512,768,1024")
    p_chunk.add_argument("--overlap-ratio", type=float, default=0.15)
    p_chunk.add_argument("--sample-size", type=int, default=30)
    p_chunk.add_argument("--top-k", type=int, default=5)
    p_chunk.add_argument("--graded-sheet", default=None, help="File Excel đã có điểm giảng viên nếu muốn tính kèm MAE theo từng chunk_size")
    p_chunk.add_argument("--judge-mode", choices=["llm", "cross-encoder"], default="llm", help="Giám khảo độc lập: 'llm' (Gemini, đồng bộ với 5.1.A, mặc định) hoặc 'cross-encoder'")
    p_chunk.add_argument("--llm-model", default=None)
    p_chunk.add_argument("--results-dir", default=str(DEFAULT_RESULTS_DIR))
    p_chunk.set_defaults(func=cmd_chunk_ablation)

    p_grad = sub.add_parser("grading", help="Thực nghiệm 5.1.B: Chấm điểm AI vs Giảng viên (MAE, RMSE, Pearson r, QWK)")
    p_grad.add_argument("--sheet", default=str(DEFAULT_GRADING_SHEET))
    p_grad.add_argument("--course", default="CNPM")
    p_grad.add_argument("--llm-model", default=None)
    p_grad.add_argument("--no-rag", action="store_true")
    p_grad.add_argument("--top-k", type=int, default=4)
    p_grad.add_argument("--sleep", type=float, default=0.5)
    p_grad.add_argument("--results-dir", default=str(DEFAULT_RESULTS_DIR))
    p_grad.set_defaults(func=cmd_grading)

    p_rep = sub.add_parser("report", help="Tổng hợp bảng Markdown và biểu đồ PNG cho Hội đồng")
    p_rep.add_argument("--benchmark-json", default=str(DEFAULT_BENCHMARK_JSON))
    p_rep.add_argument("--results-dir", default=str(DEFAULT_RESULTS_DIR))
    p_rep.set_defaults(func=cmd_report)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
