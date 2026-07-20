"""Decryption and file-splitting assets."""
from pathlib import Path
from time import perf_counter
from dagster import AssetCheckResult, AssetExecutionContext, ResourceParam, asset, asset_check
from src.resources.settings import Settings
from src.team_components.category_splitter import safe_filename_stem, split_csv_by_category
from src.utils.encryption import ENCRYPTION_KEY, decrypt_file

@asset
def decrypt_files(context: AssetExecutionContext, download_files: list[str], settings: ResourceParam[Settings]) -> list[dict]:
    """Decrypt every downloaded object using the static key; failures stop the run."""
    directory = settings.local_staging_dir / "decrypted"; directory.mkdir(parents=True, exist_ok=True)
    output: list[dict] = []
    for encrypted_path in download_files:
        destination = directory / Path(encrypted_path).with_suffix("").name; started = perf_counter()
        try:
            decrypt_file(encrypted_path, str(destination), ENCRYPTION_KEY)
        except Exception:
            context.log.exception("decryption_failed file=%s", encrypted_path); raise
        output.append({"path": str(destination), "size_bytes": destination.stat().st_size, "status": "success", "duration_seconds": round(perf_counter() - started, 3)})
    return output

def _split_by_size(source: Path, directory: Path, chunk_size_bytes: int) -> list[Path]:
    """Split CSV/text by size and copy a CSV header to every output part."""
    chunks: list[Path] = []
    with source.open("rb") as source_file:
        header = source_file.readline() if source.suffix.lower() == ".csv" else b""
        index = 0
        written = 0
        handle = None
        if not header:
            source_file.seek(0)
        try:
            for line in source_file:
                if handle is None or written + len(line) > chunk_size_bytes:
                    if handle:
                        handle.close()
                    chunk = directory / f"{safe_filename_stem(source.stem)}.part-{index:05d}{source.suffix}"
                    handle = chunk.open("wb")
                    chunks.append(chunk)
                    index += 1
                    written = 0
                    if header:
                        handle.write(header)
                        written += len(header)
                handle.write(line)
                written += len(line)
        finally:
            if handle:
                handle.close()
    return chunks


@asset
def split_files(context: AssetExecutionContext, decrypt_files: list[dict], settings: ResourceParam[Settings]) -> list[str]:
    """Split retail CSVs by category; safely size-split other CSV/text inputs."""
    target = settings.chunk_size_mb * 1024 * 1024
    directory = settings.local_staging_dir / "split"
    directory.mkdir(parents=True, exist_ok=True)
    chunks: list[str] = []
    for item in decrypt_files:
        source = Path(item["path"])
        if source.suffix.lower() not in {".csv", ".txt"}:
            raise ValueError(f"Unsupported split format: {source.name}")
        if source.suffix.lower() == ".csv":
            try:
                category_paths = split_csv_by_category(source, directory)
            except ValueError as error:
                if "category column" not in str(error):
                    raise
                context.log.info("category_column_not_found; using_size_split file=%s", source.name)
            else:
                if not category_paths:
                    raise ValueError(f"No non-empty categories found in {source.name}")
                chunks.extend(str(path) for path in category_paths)
                context.add_output_metadata({
                    f"{source.name}_split_strategy": "category",
                    f"{source.name}_category_file_count": len(category_paths),
                })
                continue
        size_paths = _split_by_size(source, directory, target)
        chunks.extend(str(path) for path in size_paths)
        context.add_output_metadata({
            f"{source.name}_split_strategy": "size",
            f"{source.name}_file_count": len(size_paths),
        })
    return chunks

@asset_check(asset=decrypt_files)
def file_decrypted_successfully(decrypt_files: list[dict]) -> AssetCheckResult:
    return AssetCheckResult(passed=all(Path(x["path"]).is_file() and x["status"] == "success" for x in decrypt_files))

@asset_check(asset=split_files)
def split_file_count_check(split_files: list[str]) -> AssetCheckResult:
    return AssetCheckResult(passed=len(split_files) > 0, metadata={"chunk_count": len(split_files)})
