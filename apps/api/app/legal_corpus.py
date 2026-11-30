"""Curated Brazilian succession legal corpus (Public Domain texts, ctresb/leis reference).

Brazilian federal statutes are in the Public Domain pursuant to Art. 8, IV of Law 9.610/1998.
Structured following the open-source `ctresb/leis` (MIT) and `danalec/legalize-br` (BSD-3-Clause)
Markdown/metadata conventions for deterministic legal-check grounding and verifiable SHA-256 hashing.
"""

from __future__ import annotations

from hashlib import sha256
from typing import TypedDict

from pydantic import BaseModel


class _RawArticle(TypedDict):
    code: str
    law_name: str
    law_number: str
    article_ref: str
    topic: str
    summary: str
    verbatim_text: str
    applies_to_classes: list[str]
    source_repo: str
    source_url: str


class LegalArticleView(BaseModel):
    code: str
    law_name: str
    law_number: str
    article_ref: str
    topic: str
    summary: str
    verbatim_text: str
    applies_to_classes: list[str]
    source_repo: str
    source_url: str
    content_sha256: str


class LegalCorpusView(BaseModel):
    source_attribution: str
    license_note: str
    disclaimer: str
    article_count: int
    corpus_merkle_root: str
    articles: list[LegalArticleView]


_RAW_ARTICLES: tuple[_RawArticle, ...] = (
    {
        "code": "CC-1784",
        "law_name": "Código Civil Brasileiro",
        "law_number": "Lei nº 10.406/2002",
        "article_ref": "Art. 1.784",
        "topic": "Abertura da sucessão (princípio da saisine)",
        "summary": "A herança transmite-se imediatamente aos herdeiros legítimos e testamentários no momento do falecimento.",
        "verbatim_text": (
            "Art. 1.784. Aberta a sucessão, a herança transmite-se, desde logo, aos herdeiros legítimos e testamentários."
        ),
        "applies_to_classes": [
            "OFFSHORE_INVESTMENT",
            "CRYPTO_WEB3",
            "REAL_ESTATE",
            "EQUITY_COMPANY",
            "BR_FINANCIAL",
            "DIGITAL_IP",
        ],
        "source_repo": "ctresb/leis (MIT) · Domínio Público (Lei 9.610/98, art. 8º, IV)",
        "source_url": "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
    },
    {
        "code": "CC-1789",
        "law_name": "Código Civil Brasileiro",
        "law_number": "Lei nº 10.406/2002",
        "article_ref": "Art. 1.789",
        "topic": "Limite da parte disponível (50%)",
        "summary": "Havendo herdeiros necessários, o titular só pode dispor livremente de metade da herança (parte disponível).",
        "verbatim_text": (
            "Art. 1.789. Havendo herdeiros necessários, o testador só poderá dispor da metade da herança."
        ),
        "applies_to_classes": [
            "OFFSHORE_INVESTMENT",
            "CRYPTO_WEB3",
            "REAL_ESTATE",
            "EQUITY_COMPANY",
            "BR_FINANCIAL",
            "DIGITAL_IP",
        ],
        "source_repo": "ctresb/leis (MIT) · Domínio Público (Lei 9.610/98, art. 8º, IV)",
        "source_url": "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
    },
    {
        "code": "CC-1829",
        "law_name": "Código Civil Brasileiro",
        "law_number": "Lei nº 10.406/2002",
        "article_ref": "Art. 1.829",
        "topic": "Ordem da vocação hereditária",
        "summary": "Define a ordem legal de sucessão: descendentes (em concorrência com cônjuge), ascendentes, cônjuge sobrevivente e colaterais.",
        "verbatim_text": (
            "Art. 1.829. A sucessão legítima defere-se na ordem seguinte: I - aos descendentes, em concorrência com o cônjuge sobrevivente, "
            "salvo se casado este com o falecido no regime da comunhão universal, ou no da separação obrigatória de bens; "
            "II - aos ascendentes, em concorrência com o cônjuge; III - ao cônjuge sobrevivente; IV - aos colaterais."
        ),
        "applies_to_classes": [
            "OFFSHORE_INVESTMENT",
            "CRYPTO_WEB3",
            "REAL_ESTATE",
            "EQUITY_COMPANY",
            "BR_FINANCIAL",
            "DIGITAL_IP",
        ],
        "source_repo": "ctresb/leis (MIT) · Domínio Público (Lei 9.610/98, art. 8º, IV)",
        "source_url": "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
    },
    {
        "code": "CC-1845",
        "law_name": "Código Civil Brasileiro",
        "law_number": "Lei nº 10.406/2002",
        "article_ref": "Art. 1.845",
        "topic": "Definição de herdeiros necessários",
        "summary": "Descendentes, ascendentes e cônjuge são herdeiros necessários com proteção legal obrigatória.",
        "verbatim_text": (
            "Art. 1.845. São herdeiros necessários os descendentes, os ascendentes e o cônjuge."
        ),
        "applies_to_classes": [
            "OFFSHORE_INVESTMENT",
            "CRYPTO_WEB3",
            "REAL_ESTATE",
            "EQUITY_COMPANY",
            "BR_FINANCIAL",
            "DIGITAL_IP",
        ],
        "source_repo": "ctresb/leis (MIT) · Domínio Público (Lei 9.610/98, art. 8º, IV)",
        "source_url": "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
    },
    {
        "code": "CC-1846",
        "law_name": "Código Civil Brasileiro",
        "law_number": "Lei nº 10.406/2002",
        "article_ref": "Art. 1.846",
        "topic": "Reserva obrigatória da legítima (50%)",
        "summary": "Metade dos bens sujeitos a inventário pertence de pleno direito aos herdeiros necessários.",
        "verbatim_text": (
            "Art. 1.846. Pertence aos herdeiros necessários, de pleno direito, a metade dos bens da herança, constituindo a legítima."
        ),
        "applies_to_classes": [
            "OFFSHORE_INVESTMENT",
            "CRYPTO_WEB3",
            "REAL_ESTATE",
            "EQUITY_COMPANY",
            "BR_FINANCIAL",
            "DIGITAL_IP",
        ],
        "source_repo": "ctresb/leis (MIT) · Domínio Público (Lei 9.610/98, art. 8º, IV)",
        "source_url": "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
    },
    {
        "code": "CC-794",
        "law_name": "Código Civil Brasileiro",
        "law_number": "Lei nº 10.406/2002",
        "article_ref": "Art. 794",
        "topic": "Seguro de vida e previdência (VGBL/PGBL) fora do inventário",
        "summary": "O capital estipulado em seguro de vida e planos equiparados não integra a herança nem o cálculo da legítima.",
        "verbatim_text": (
            "Art. 794. No seguro de vida ou de acidentes pessoais para o caso de morte, o capital estipulado não está sujeito "
            "às dívidas do segurado, nem se considera herança para todos os efeitos de direito."
        ),
        "applies_to_classes": ["PENSION_INSURANCE"],
        "source_repo": "ctresb/leis (MIT) · Domínio Público (Lei 9.610/98, art. 8º, IV)",
        "source_url": "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
    },
    {
        "code": "CC-1028",
        "law_name": "Código Civil Brasileiro",
        "law_number": "Lei nº 10.406/2002",
        "article_ref": "Art. 1.028",
        "topic": "Sucessão de cotas empresariais (LTDA / Holding)",
        "summary": "No falecimento de sócio, liquidam-se as cotas salvo cláusula expressa no contrato social prevendo ingresso dos herdeiros.",
        "verbatim_text": (
            "Art. 1.028. No caso de morte de sócio, liquidar-se-á sua quota, salvo: I - se o contrato dispuser diferentemente; "
            "II - se os sócios remanescentes optarem pela dissolução da sociedade; III - se, por acordo com os herdeiros, "
            "regular-se a substituição do sócio falecido."
        ),
        "applies_to_classes": ["EQUITY_COMPANY"],
        "source_repo": "ctresb/leis (MIT) · Domínio Público (Lei 9.610/98, art. 8º, IV)",
        "source_url": "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
    },
    {
        "code": "CC-1690",
        "law_name": "Código Civil Brasileiro",
        "law_number": "Lei nº 10.406/2002",
        "article_ref": "Art. 1.690 e Art. 1.748",
        "topic": "Proteção patrimonial de herdeiro menor ou incapaz",
        "summary": "Atos de disposição patrimonial de menor exigem representação legal regular e controle de proteção.",
        "verbatim_text": (
            "Art. 1.690. Compete aos pais, e na falta de um deles ao outro, com exclusividade, representar os filhos menores "
            "de dezesseis anos, bem como assisti-los até completarem a maioridade ou serem emancipados."
        ),
        "applies_to_classes": [
            "OFFSHORE_INVESTMENT",
            "CRYPTO_WEB3",
            "REAL_ESTATE",
            "EQUITY_COMPANY",
            "BR_FINANCIAL",
            "PENSION_INSURANCE",
            "DIGITAL_IP",
        ],
        "source_repo": "ctresb/leis (MIT) · Domínio Público (Lei 9.610/98, art. 8º, IV)",
        "source_url": "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
    },
    {
        "code": "CPC-610",
        "law_name": "Código de Processo Civil + Res. CNJ 571/2024",
        "law_number": "Lei nº 13.105/2015",
        "article_ref": "Art. 610 (e §1º)",
        "topic": "Inventário extrajudicial em cartório",
        "summary": "Permite partilha por escritura pública quando há consenso e assistência jurídica, observando regras específicas para menores e testamentos.",
        "verbatim_text": (
            "Art. 610. Havendo testamento ou interessado incapaz, proceder-se-á ao inventário judicial. "
            "§ 1º Se todos forem capazes e concordes, o inventário e a partilha poderão ser feitos por escritura pública, "
            "a qual constituirá documento hábil para qualquer ato de registro, bem como para levantamento de importância depositada em instituições financeiras."
        ),
        "applies_to_classes": ["REAL_ESTATE", "BR_FINANCIAL", "EQUITY_COMPANY"],
        "source_repo": "ctresb/leis (MIT) · Domínio Público (Lei 9.610/98, art. 8º, IV)",
        "source_url": "https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2015/lei/l13105.htm",
    },
    {
        "code": "LINDB-10",
        "law_name": "LINDB + Marco de Offshores",
        "law_number": "Decreto-Lei nº 4.657/1942 + Lei nº 14.754/2023",
        "article_ref": "Art. 10 (LINDB)",
        "topic": "Sucessão internacional e investimentos no exterior",
        "summary": "A sucessão por morte obedece à lei do domicílio do falecido, exigindo conferência documental bilíngue e conformidade tributária para bens no exterior.",
        "verbatim_text": (
            "Art. 10. A sucessão por morte ou por ausência obedece à lei do país em que domiciliado o defunto ou o desaparecido, "
            "qualquer que seja a natureza e a situação dos bens."
        ),
        "applies_to_classes": ["OFFSHORE_INVESTMENT"],
        "source_repo": "danalec/legalize-br (BSD-3-Clause) · Domínio Público",
        "source_url": "https://www.planalto.gov.br/ccivil_03/decreto-lei/del4657compilado.htm",
    },
    {
        "code": "L14478-CRYPTO",
        "law_name": "Marco Legal dos Ativos Virtuais",
        "law_number": "Lei nº 14.478/2022",
        "article_ref": "Arts. 2º e 3º",
        "topic": "Regulação e rastreabilidade de criptoativos",
        "summary": "Define ativo virtual como representação digital de valor negociável eletronicamente, exigindo governança, segregação e prevenção a fraudes.",
        "verbatim_text": (
            "Art. 3º Para os efeitos desta Lei, considera-se ativo virtual a representação digital de valor que pode ser "
            "negociada ou transferida por meios eletrônicos e utilizada para realização de pagamentos ou com propósito de investimento."
        ),
        "applies_to_classes": ["CRYPTO_WEB3", "DIGITAL_IP"],
        "source_repo": "ctresb/leis (MIT) · Domínio Público (Lei 9.610/98, art. 8º, IV)",
        "source_url": "https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2022/lei/l14478.htm",
    },
    {
        "code": "CF-155-ITCMD",
        "law_name": "Constituição Federal (redação EC 132/2023)",
        "law_number": "CF/1988",
        "article_ref": "Art. 155, I e §1º",
        "topic": "ITCMD sobre imóveis, ativos financeiros e bens no exterior",
        "summary": "Estabelece a competência estadual do imposto causa mortis (ITCMD) com progressividade e regras específicas para imóveis e bens no exterior.",
        "verbatim_text": (
            "Art. 155. Compete aos Estados e ao Distrito Federal instituir impostos sobre: I - transmissão causa mortis e doação, "
            "de quaisquer bens ou direitos (ITCMD), observada a progressividade em razão do valor do quinhão, do legado ou da doação."
        ),
        "applies_to_classes": [
            "REAL_ESTATE",
            "OFFSHORE_INVESTMENT",
            "BR_FINANCIAL",
            "EQUITY_COMPANY",
            "CRYPTO_WEB3",
        ],
        "source_repo": "abjur/constituicao · ctresb/leis (MIT) · Domínio Público",
        "source_url": "https://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm",
    },
)


def _article_hash(raw: _RawArticle) -> str:
    payload = f"{raw['code']}|{raw['law_number']}|{raw['article_ref']}|{raw['verbatim_text']}"
    return sha256(payload.encode()).hexdigest()


def compute_merkle_root(hex_hashes: list[str]) -> str:
    """Compute deterministic SHA-256 Merkle root matching ContinuumSuccessionVault.verifyAssetLeaf."""
    if not hex_hashes:
        return "0x" + ("0" * 64)
    level = [bytes.fromhex(h.removeprefix("0x")) for h in hex_hashes]
    while len(level) > 1:
        next_level: list[bytes] = []
        for idx in range(0, len(level), 2):
            left = level[idx]
            right = level[idx + 1] if idx + 1 < len(level) else left
            ordered = left + right if left <= right else right + left
            next_level.append(sha256(ordered).digest())
        level = next_level
    return "0x" + level[0].hex()


def get_legal_articles() -> list[LegalArticleView]:
    articles: list[LegalArticleView] = []
    for raw in _RAW_ARTICLES:
        articles.append(
            LegalArticleView(
                code=str(raw["code"]),
                law_name=str(raw["law_name"]),
                law_number=str(raw["law_number"]),
                article_ref=str(raw["article_ref"]),
                topic=str(raw["topic"]),
                summary=str(raw["summary"]),
                verbatim_text=str(raw["verbatim_text"]),
                applies_to_classes=list(raw["applies_to_classes"]),
                source_repo=str(raw["source_repo"]),
                source_url=str(raw["source_url"]),
                content_sha256=_article_hash(raw),
            )
        )
    return articles


def get_legal_corpus_view(
    *, query: str | None = None, asset_class: str | None = None
) -> LegalCorpusView:
    all_articles = get_legal_articles()
    corpus_root = compute_merkle_root([item.content_sha256 for item in all_articles])

    filtered = all_articles
    if asset_class:
        normalized_class = asset_class.strip().upper()
        filtered = [a for a in filtered if normalized_class in a.applies_to_classes]
    if query:
        q = query.strip().lower()
        filtered = [
            a
            for a in filtered
            if q in a.code.lower()
            or q in a.law_name.lower()
            or q in a.article_ref.lower()
            or q in a.topic.lower()
            or q in a.summary.lower()
            or q in a.verbatim_text.lower()
        ]

    return LegalCorpusView(
        source_attribution="Base curada com textos oficiais de Domínio Público referenciados em ctresb/leis (MIT) e danalec/legalize-br (BSD-3-Clause).",
        license_note="Textos legais sem direitos autorais (Lei 9.610/98, art. 8º, IV). Zero dependências copyleft.",
        disclaimer="Referência estruturada para demonstração técnica. Não constitui parecer jurídico oficial nem substitui cartório ou advocacia especializada.",
        article_count=len(filtered),
        corpus_merkle_root=corpus_root,
        articles=filtered,
    )


def get_articles_by_codes(codes: list[str]) -> list[LegalArticleView]:
    by_code = {article.code: article for article in get_legal_articles()}
    return [by_code[code] for code in codes if code in by_code]
