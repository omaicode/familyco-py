from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .base import BackendConversionResult, BackendError


@dataclass(frozen=True)
class DoclingBackendConfig:
    num_threads: int
    disable_ocr: bool
    force_ocr: bool
    enable_table_structure: bool
    ocr_languages: list[str]


class MissingDoclingDependenciesError(RuntimeError):
    pass


class DoclingBackend:
    def __init__(self, file_extensions: set[str], config: DoclingBackendConfig) -> None:
        self._config = config
        self._converter: Any | None = None
        self._success_statuses: set[Any] = set()
        self._partial_success_status: Any | None = None
        self._build(file_extensions=file_extensions)

    def _build(self, file_extensions: set[str]) -> None:
        os.environ["DOCLING_NUM_THREADS"] = str(self._config.num_threads)
        os.environ.setdefault("OMP_NUM_THREADS", str(self._config.num_threads))
        os.environ.setdefault("MKL_NUM_THREADS", str(self._config.num_threads))

        try:
            from docling.datamodel.accelerator_options import (
                AcceleratorDevice,
                AcceleratorOptions,
            )
            from docling.datamodel.base_models import ConversionStatus, InputFormat
            from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions
            from docling.document_converter import (
                DocumentConverter,
                ImageFormatOption,
                PdfFormatOption,
            )
        except ImportError as error:
            raise MissingDoclingDependenciesError(
                "Docling dependencies are missing. Install with: "
                "pip install 'docling>=2.0.0' 'rapidocr-onnxruntime>=1.3.0'"
            ) from error

        self._ensure_docling_builtin_plugins()

        extension_to_input_format = {
            ".pdf": InputFormat.PDF,
            ".png": InputFormat.IMAGE,
            ".jpg": InputFormat.IMAGE,
            ".jpeg": InputFormat.IMAGE,
            ".tif": InputFormat.IMAGE,
            ".tiff": InputFormat.IMAGE,
            ".bmp": InputFormat.IMAGE,
            ".webp": InputFormat.IMAGE,
            ".docx": InputFormat.DOCX,
            ".pptx": InputFormat.PPTX,
            ".xlsx": InputFormat.XLSX,
            ".html": InputFormat.HTML,
            ".htm": InputFormat.HTML,
            ".md": InputFormat.MD,
            ".txt": InputFormat.MD,
            ".csv": InputFormat.CSV,
            ".adoc": InputFormat.ASCIIDOC,
            ".asciidoc": InputFormat.ASCIIDOC,
            ".asc": InputFormat.ASCIIDOC,
            ".tex": InputFormat.LATEX,
            ".latex": InputFormat.LATEX,
        }
        requested_formats = {
            extension_to_input_format[extension]
            for extension in file_extensions
            if extension in extension_to_input_format
        }

        cpu_accelerator = AcceleratorOptions(
            device=AcceleratorDevice.CPU,
            num_threads=self._config.num_threads,
        )
        pdf_pipeline_options = PdfPipelineOptions(
            accelerator_options=cpu_accelerator,
            do_ocr=not self._config.disable_ocr,
            do_table_structure=self._config.enable_table_structure,
            do_code_enrichment=False,
            do_formula_enrichment=False,
            do_picture_description=False,
            do_picture_classification=False,
            generate_page_images=False,
            generate_picture_images=False,
            images_scale=1.0,
            ocr_options=RapidOcrOptions(
                backend="onnxruntime",
                lang=self._config.ocr_languages,
                force_full_page_ocr=self._config.force_ocr,
            ),
        )
        format_options = {}
        if InputFormat.PDF in requested_formats:
            format_options[InputFormat.PDF] = PdfFormatOption(
                pipeline_options=pdf_pipeline_options
            )
        if InputFormat.IMAGE in requested_formats:
            format_options[InputFormat.IMAGE] = ImageFormatOption(
                pipeline_options=pdf_pipeline_options
            )

        self._converter = DocumentConverter(
            allowed_formats=sorted(requested_formats, key=lambda fmt: fmt.value),
            format_options=format_options or None,
        )
        self._success_statuses = {
            ConversionStatus.SUCCESS,
            ConversionStatus.PARTIAL_SUCCESS,
        }
        self._partial_success_status = ConversionStatus.PARTIAL_SUCCESS

    def _ensure_docling_builtin_plugins(self) -> None:
        # PyInstaller binaries may not expose package entry points to importlib.metadata.
        from docling.models.factories import (
            get_layout_factory,
            get_ocr_factory,
            get_picture_description_factory,
            get_table_structure_factory,
        )
        from docling.models.plugins import defaults as docling_defaults

        defaults_module_name = docling_defaults.__name__
        plugin_name = "docling_defaults"
        loaders = (
            (get_ocr_factory, docling_defaults.ocr_engines),
            (get_picture_description_factory, docling_defaults.picture_description),
            (get_layout_factory, docling_defaults.layout_engines),
            (get_table_structure_factory, docling_defaults.table_structure_engines),
        )
        for get_factory, get_config in loaders:
            for allow_external_plugins in (False, True):
                factory = get_factory(allow_external_plugins=allow_external_plugins)
                if factory.registered_kind:
                    continue
                factory.process_plugin(
                    config=get_config(),
                    plugin_name=plugin_name,
                    plugin_module_name=defaults_module_name,
                )

    def convert(self, file_path: Path, page_range: tuple[int, int]) -> BackendConversionResult:
        if self._converter is None:
            raise RuntimeError("Docling converter is not initialized.")

        conversion_result = self._converter.convert(
            file_path,
            raises_on_error=False,
            page_range=page_range,
        )

        if conversion_result.status in self._success_statuses:
            status = (
                "partial_success"
                if conversion_result.status == self._partial_success_status
                else "success"
            )
            return BackendConversionResult(
                status=status,
                document=conversion_result.document,
            )

        return BackendConversionResult(
            status="failed",
            errors=[
                BackendError(
                    component=error.component_type,
                    message=error.error_message,
                )
                for error in conversion_result.errors
            ],
        )
