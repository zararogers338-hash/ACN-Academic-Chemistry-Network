"""
ACN v3.1 - Enhanced File Handler
完整的文件解析器实现，支持所有常见格式
修复：编码检测、异常处理
"""

import re
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from enum import Enum

# Document parsing
import PyPDF2
import fitz  # PyMuPDF
import docx
from pptx import Presentation
import openpyxl

# Text processing
import chardet
import pandas as pd

logger = logging.getLogger(__name__)


class FileType(Enum):
    """支持的文件类型"""
    PDF = "pdf"
    DOCX = "docx"
    DOC = "doc"
    TXT = "txt"
    CSV = "csv"
    JSON = "json"
    PPTX = "pptx"
    XLSX = "xlsx"
    MD = "md"
    UNKNOWN = "unknown"


@dataclass
class ParseResult:
    """解析结果数据类"""
    success: bool
    content: str
    metadata: Dict[str, Any]
    error: Optional[str] = None
    file_type: str = "unknown"
    encoding: str = "utf-8"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "content": self.content,
            "metadata": self.metadata,
            "error": self.error,
            "file_type": self.file_type,
            "encoding": self.encoding
        }


class EnhancedFileHandler:
    """增强的文件处理器"""
    
    # 支持的编码列表（按优先级）
    ENCODINGS = ['utf-8', 'utf-8-sig', 'gbk', 'gb18030', 'gb2312', 
                 'latin1', 'iso-8859-1', 'windows-1252', 'cp1252']
    
    # 文件类型映射
    FILE_EXTENSIONS = {
        '.pdf': FileType.PDF,
        '.docx': FileType.DOCX,
        '.doc': FileType.DOC,
        '.txt': FileType.TXT,
        '.csv': FileType.CSV,
        '.json': FileType.JSON,
        '.pptx': FileType.PPTX,
        '.xlsx': FileType.XLSX,
        '.xls': FileType.XLSX,
        '.md': FileType.MD,
    }
    
    def __init__(self):
        """初始化解析器"""
        self.parsers = {
            FileType.PDF: self._parse_pdf,
            FileType.DOCX: self._parse_docx,
            FileType.DOC: self._parse_doc,
            FileType.TXT: self._parse_txt,
            FileType.CSV: self._parse_csv,
            FileType.JSON: self._parse_json,
            FileType.PPTX: self._parse_pptx,
            FileType.XLSX: self._parse_xlsx,
            FileType.MD: self._parse_txt,  # MD用TXT解析器
        }
        
    def parse_file(self, file_path: str) -> ParseResult:
        """
        解析文件主入口
        
        Args:
            file_path: 文件路径
            
        Returns:
            ParseResult: 解析结果
        """
        try:
            path = Path(file_path)
            
            if not path.exists():
                return ParseResult(
                    success=False,
                    content="",
                    metadata={},
                    error=f"文件不存在: {file_path}"
                )
            
            # 检测文件类型
            file_type = self._detect_file_type(path)
            
            if file_type == FileType.UNKNOWN:
                return ParseResult(
                    success=False,
                    content="",
                    metadata={},
                    error=f"不支持的文件类型: {path.suffix}"
                )
            
            # 调用对应的解析器
            parser = self.parsers.get(file_type)
            if not parser:
                return ParseResult(
                    success=False,
                    content="",
                    metadata={},
                    error=f"未实现的解析器: {file_type.value}"
                )
            
            logger.info(f"开始解析文件: {path.name} (类型: {file_type.value})")
            result = parser(path)
            result.file_type = file_type.value
            
            logger.info(f"解析完成: {len(result.content)} 字符")
            return result
            
        except Exception as e:
            logger.error(f"解析文件失败: {str(e)}", exc_info=True)
            return ParseResult(
                success=False,
                content="",
                metadata={},
                error=f"解析异常: {str(e)}"
            )
    
    def _detect_file_type(self, path: Path) -> FileType:
        """检测文件类型"""
        suffix = path.suffix.lower()
        return self.FILE_EXTENSIONS.get(suffix, FileType.UNKNOWN)
    
    def _detect_encoding(self, file_path: Path) -> str:
        """智能检测文件编码"""
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read(10000)  # 读取前10KB
                result = chardet.detect(raw_data)
                encoding = result.get('encoding', 'utf-8')
                confidence = result.get('confidence', 0)
                
                if confidence > 0.7 and encoding:
                    logger.info(f"检测到编码: {encoding} (置信度: {confidence:.2f})")
                    return encoding
                else:
                    logger.warning(f"编码检测置信度较低: {confidence:.2f}，使用utf-8")
                    return 'utf-8'
        except Exception as e:
            logger.warning(f"编码检测失败: {str(e)}，使用utf-8")
            return 'utf-8'
    
    def _parse_pdf(self, path: Path) -> ParseResult:
        """
        解析PDF文件
        优先使用PyMuPDF，失败则降级到PyPDF2
        """
        metadata = {
            "pages": 0,
            "parser": "unknown",
            "encrypted": False
        }
        
        # 方法1: PyMuPDF (最佳)
        try:
            doc = fitz.open(str(path))
            metadata["encrypted"] = doc.is_encrypted
            metadata["pages"] = len(doc)
            metadata["parser"] = "PyMuPDF"
            
            if doc.is_encrypted:
                # 尝试空密码
                if not doc.authenticate(""):
                    doc.close()
                    return ParseResult(
                        success=False,
                        content="",
                        metadata=metadata,
                        error="PDF已加密，需要密码才能读取"
                    )
            
            text_parts = []
            for page_num, page in enumerate(doc, 1):
                text = page.get_text()
                if text.strip():
                    text_parts.append(f"--- 第 {page_num} 页 ---\n{text}")
            
            content = "\n\n".join(text_parts)
            doc.close()
            
            if content.strip():
                return ParseResult(
                    success=True,
                    content=content,
                    metadata=metadata
                )
        except Exception as e:
            logger.warning(f"PyMuPDF解析失败: {str(e)}，尝试PyPDF2")
        
        # 方法2: PyPDF2 (备用)
        try:
            with open(path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                metadata["pages"] = len(reader.pages)
                metadata["parser"] = "PyPDF2"
                metadata["encrypted"] = reader.is_encrypted
                
                if reader.is_encrypted:
                    return ParseResult(
                        success=False,
                        content="",
                        metadata=metadata,
                        error="PDF已加密，PyPDF2无法解密"
                    )
                
                text_parts = []
                for page_num, page in enumerate(reader.pages, 1):
                    text = page.extract_text()
                    if text and text.strip():
                        text_parts.append(f"--- 第 {page_num} 页 ---\n{text}")
                
                content = "\n\n".join(text_parts)
                
                return ParseResult(
                    success=True,
                    content=content,
                    metadata=metadata
                )
        except Exception as e:
            return ParseResult(
                success=False,
                content="",
                metadata=metadata,
                error=f"PDF解析失败: {str(e)}"
            )
    
    def _parse_docx(self, path: Path) -> ParseResult:
        """解析DOCX文件"""
        try:
            doc = docx.Document(str(path))
            
            text_parts = []
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            
            # 提取表格
            table_texts = []
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join([cell.text.strip() for cell in row.cells])
                    if row_text.strip():
                        table_texts.append(row_text)
            
            content = "\n".join(text_parts)
            if table_texts:
                content += "\n\n=== 表格数据 ===\n" + "\n".join(table_texts)
            
            metadata = {
                "paragraphs": len(doc.paragraphs),
                "tables": len(doc.tables),
                "parser": "python-docx"
            }
            
            return ParseResult(
                success=True,
                content=content,
                metadata=metadata
            )
        except Exception as e:
            return ParseResult(
                success=False,
                content="",
                metadata={},
                error=f"DOCX解析失败: {str(e)}"
            )
    
    def _parse_doc(self, path: Path) -> ParseResult:
        """
        解析DOC文件（旧格式）
        先尝试用python-docx，失败则返回错误提示
        """
        try:
            # 尝试用docx库（可能成功）
            result = self._parse_docx(path)
            if result.success:
                result.metadata["parser"] = "python-docx (DOC)"
                return result
        except:
            pass
        
        return ParseResult(
            success=False,
            content="",
            metadata={},
            error="不支持旧版DOC格式，请转换为DOCX或使用LibreOffice转换"
        )
    
    def _parse_txt(self, path: Path) -> ParseResult:
        """解析文本文件，智能检测编码"""
        # 检测编码
        detected_encoding = self._detect_encoding(path)
        
        # 尝试多种编码
        for encoding in [detected_encoding] + self.ENCODINGS:
            try:
                with open(path, 'r', encoding=encoding) as f:
                    content = f.read()
                
                metadata = {
                    "encoding": encoding,
                    "lines": len(content.split('\n')),
                    "chars": len(content)
                }
                
                return ParseResult(
                    success=True,
                    content=content,
                    metadata=metadata,
                    encoding=encoding
                )
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.warning(f"编码 {encoding} 解析失败: {str(e)}")
                continue
        
        return ParseResult(
            success=False,
            content="",
            metadata={},
            error="无法确定文本编码，尝试了所有常见编码均失败"
        )
    
    def _parse_csv(self, path: Path) -> ParseResult:
        """解析CSV文件"""
        try:
            # 尝试多种编码读取
            df = None
            used_encoding = 'utf-8'
            
            for encoding in self.ENCODINGS:
                try:
                    df = pd.read_csv(path, encoding=encoding)
                    used_encoding = encoding
                    break
                except:
                    continue
            
            if df is None:
                return ParseResult(
                    success=False,
                    content="",
                    metadata={},
                    error="无法读取CSV文件"
                )
            
            # 转换为文本格式
            content = df.to_string(index=False)
            
            metadata = {
                "rows": len(df),
                "columns": len(df.columns),
                "encoding": used_encoding,
                "column_names": list(df.columns)
            }
            
            return ParseResult(
                success=True,
                content=content,
                metadata=metadata,
                encoding=used_encoding
            )
        except Exception as e:
            return ParseResult(
                success=False,
                content="",
                metadata={},
                error=f"CSV解析失败: {str(e)}"
            )
    
    def _parse_json(self, path: Path) -> ParseResult:
        """解析JSON文件"""
        try:
            # 尝试多种编码
            for encoding in self.ENCODINGS:
                try:
                    with open(path, 'r', encoding=encoding) as f:
                        data = json.load(f)
                    break
                except:
                    continue
            else:
                return ParseResult(
                    success=False,
                    content="",
                    metadata={},
                    error="JSON解析失败：无法确定编码"
                )
            
            # 转换为可读文本
            content = json.dumps(data, indent=2, ensure_ascii=False)
            
            metadata = {
                "type": type(data).__name__,
                "size": len(str(data))
            }
            
            return ParseResult(
                success=True,
                content=content,
                metadata=metadata
            )
        except Exception as e:
            return ParseResult(
                success=False,
                content="",
                metadata={},
                error=f"JSON解析失败: {str(e)}"
            )
    
    def _parse_pptx(self, path: Path) -> ParseResult:
        """解析PPTX文件"""
        try:
            prs = Presentation(str(path))
            
            text_parts = []
            for slide_num, slide in enumerate(prs.slides, 1):
                slide_texts = [f"=== 幻灯片 {slide_num} ==="]
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_texts.append(shape.text)
                text_parts.append("\n".join(slide_texts))
            
            content = "\n\n".join(text_parts)
            
            metadata = {
                "slides": len(prs.slides),
                "parser": "python-pptx"
            }
            
            return ParseResult(
                success=True,
                content=content,
                metadata=metadata
            )
        except Exception as e:
            return ParseResult(
                success=False,
                content="",
                metadata={},
                error=f"PPTX解析失败: {str(e)}"
            )
    
    def _parse_xlsx(self, path: Path) -> ParseResult:
        """解析XLSX文件"""
        try:
            wb = openpyxl.load_workbook(path, data_only=True)
            
            text_parts = []
            for sheet_name in wb.sheetnames:
                sheet = wb[sheet_name]
                text_parts.append(f"=== 工作表: {sheet_name} ===")
                
                for row in sheet.iter_rows(values_only=True):
                    row_text = " | ".join([str(cell) if cell is not None else "" for cell in row])
                    if row_text.strip():
                        text_parts.append(row_text)
            
            content = "\n".join(text_parts)
            
            metadata = {
                "sheets": len(wb.sheetnames),
                "sheet_names": wb.sheetnames,
                "parser": "openpyxl"
            }
            
            return ParseResult(
                success=True,
                content=content,
                metadata=metadata
            )
        except Exception as e:
            return ParseResult(
                success=False,
                content="",
                metadata={},
                error=f"XLSX解析失败: {str(e)}"
            )


# 全局实例
file_handler = EnhancedFileHandler()


def parse_file(file_path: str) -> Dict[str, Any]:
    """
    便捷函数：解析文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        解析结果字典
    """
    result = file_handler.parse_file(file_path)
    return result.to_dict()


if __name__ == "__main__":
    # 测试代码
    import sys
    
    if len(sys.argv) > 1:
        result = parse_file(sys.argv[1])
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print("用法: python file_handler.py <文件路径>")
