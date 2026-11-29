"""OCR de arquivos enviados pelo professor (interface + mock).

O mock lê arquivos de texto como estão e, para imagens/PDF, devolve uma folha de
exercícios de exemplo (OCR simulado), deixando claro que é simulação.
"""

from dataclasses import dataclass

SIMULATED_SHEET = """Lista de exercícios - Frações (6º ano)
1. Qual fração é maior: 2/3 ou 3/5?
a) 2/3
b) 3/5
c) São iguais
2. Quanto é 1/4 + 2/4?
3. Joana comeu 3/8 de uma pizza. Que fração da pizza sobrou?
a) 5/8
b) 3/8
c) 1/2
d) 8/3
"""


@dataclass(frozen=True)
class OcrResult:
    text: str
    engine: str
    simulated: bool


class MockOcr:
    name = "mock"

    def extract(self, filename: str, data: bytes) -> OcrResult:
        if filename.lower().endswith((".txt", ".md")):
            try:
                return OcrResult(data.decode("utf-8"), "texto (sem OCR)", False)
            except UnicodeDecodeError:
                pass
        return OcrResult(SIMULATED_SHEET, "ocr:mock (imagem simulada)", True)


class LLMOcr:
    """OCR pela visão do LLM real (imagens e PDF). Se falhar, cai no mock com aviso."""

    name = "llm"

    def __init__(self, provider):
        self.provider = provider

    def extract(self, filename: str, data: bytes) -> OcrResult:
        from app.llm.base import LLMUnavailable

        if filename.lower().endswith((".txt", ".md")):
            return MockOcr().extract(filename, data)
        try:
            return OcrResult(self.provider.transcribe(filename, data), f"ocr:{self.provider.name}", False)
        except LLMUnavailable:
            return MockOcr().extract(filename, data)


def get_ocr():
    from app.config import get_settings
    from app.llm import get_provider

    provider = get_provider()
    # OCR_PROVIDER=llm usa a visão do provedor configurado; "anthropic"/"gemini" exigem que seja ele.
    wanted = get_settings().ocr_provider
    if (wanted == "llm" or wanted == provider.name) and hasattr(provider, "transcribe"):
        return LLMOcr(provider)
    return MockOcr()
