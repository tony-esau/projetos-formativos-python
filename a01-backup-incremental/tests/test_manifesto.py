"""Testes da montagem, comparação e gravação de manifestos."""

from datetime import datetime
from pathlib import Path

from backup.hashing import hash_arquivo
from backup.manifesto import (
    comparar,
    formatar_data,
    gravar_manifesto,
    ler_manifesto,
    listar_versoes,
    montar_manifesto,
    montar_retrato,
    ultimo_manifesto,
)

MOMENTO = datetime(2026, 12, 20, 9, 15, 0)


def test_formatar_data_no_padrao_brasileiro() -> None:
    """A data sai como dd/mm/aaaa hh:mm:ss."""
    assert formatar_data(MOMENTO) == "20/12/2026 09:15:00"


def test_retrato_lista_todos_os_arquivos(origem: Path) -> None:
    """O retrato tem cada arquivo, com caminho relativo e barras "/"."""
    retrato = montar_retrato(origem)
    assert sorted(retrato) == [
        "documentos/dados.bin",
        "documentos/relatório.txt",
        "notas.txt",
    ]


def test_retrato_guarda_hash_e_tamanho(origem: Path) -> None:
    """Cada arquivo do retrato traz o hash e o tamanho corretos."""
    retrato = montar_retrato(origem)
    dados = retrato["notas.txt"]
    assert dados["hash"] == hash_arquivo(origem / "notas.txt")
    assert dados["tamanho"] == (origem / "notas.txt").stat().st_size
    assert "modificado_em" in dados


def test_retrato_respeita_funcao_de_ignorar(origem: Path) -> None:
    """Arquivos para os quais ignorar devolve True ficam de fora."""
    retrato = montar_retrato(origem, ignorar=lambda c: c.endswith(".bin"))
    assert "documentos/dados.bin" not in retrato
    assert "notas.txt" in retrato


def test_comparar_sem_mudancas(origem: Path) -> None:
    """Dois retratos iguais não têm nada para copiar."""
    retrato = montar_retrato(origem)
    diferencas = comparar(retrato, montar_retrato(origem))
    assert diferencas.para_copiar() == []
    assert diferencas.removidos == []
    assert len(diferencas.inalterados) == 3


def test_comparar_com_retrato_vazio(origem: Path) -> None:
    """No primeiro backup, todos os arquivos são novos."""
    retrato = montar_retrato(origem)
    diferencas = comparar({}, retrato)
    assert diferencas.novos == sorted(retrato)
    assert diferencas.alterados == []


def test_comparar_detecta_novo_alterado_e_removido(origem: Path) -> None:
    """Cada tipo de mudança cai na lista certa."""
    anterior = montar_retrato(origem)
    (origem / "notas.txt").write_text("nota mudada", encoding="utf-8")
    (origem / "novo.txt").write_text("novo", encoding="utf-8")
    (origem / "documentos" / "dados.bin").unlink()

    diferencas = comparar(anterior, montar_retrato(origem))

    assert diferencas.novos == ["novo.txt"]
    assert diferencas.alterados == ["notas.txt"]
    assert diferencas.removidos == ["documentos/dados.bin"]
    assert diferencas.inalterados == ["documentos/relatório.txt"]
    assert diferencas.para_copiar() == ["notas.txt", "novo.txt"]


def test_manifesto_inicial_aponta_para_a_propria_versao(
    origem: Path,
) -> None:
    """No primeiro backup, todo arquivo fica na versão criada."""
    retrato = montar_retrato(origem)
    manifesto = montar_manifesto(
        "v1", retrato, None, comparar({}, retrato), MOMENTO
    )
    assert manifesto["versao"] == "v1"
    assert manifesto["criado_em"] == "20/12/2026 09:15:00"
    assert manifesto["removidos"] == []
    versoes = {dados["versao"] for dados in manifesto["arquivos"].values()}
    assert versoes == {"v1"}


def test_inalterado_continua_na_versao_anterior(origem: Path) -> None:
    """Só o que mudou aponta para a nova versão."""
    retrato1 = montar_retrato(origem)
    manifesto1 = montar_manifesto(
        "v1", retrato1, None, comparar({}, retrato1), MOMENTO
    )
    (origem / "notas.txt").write_text("nota mudada", encoding="utf-8")
    (origem / "documentos" / "dados.bin").unlink()
    retrato2 = montar_retrato(origem)
    diferencas = comparar(retrato1, retrato2)

    manifesto2 = montar_manifesto(
        "v2", retrato2, manifesto1, diferencas, MOMENTO
    )

    arquivos = manifesto2["arquivos"]
    assert arquivos["notas.txt"]["versao"] == "v2"
    assert arquivos["documentos/relatório.txt"]["versao"] == "v1"
    assert "documentos/dados.bin" not in arquivos
    assert manifesto2["removidos"] == ["documentos/dados.bin"]


def test_gravar_e_ler_manifesto(tmp_path: Path, origem: Path) -> None:
    """O manifesto lido é igual ao gravado, inclusive com acentos."""
    retrato = montar_retrato(origem)
    manifesto = montar_manifesto(
        "v1", retrato, None, comparar({}, retrato), MOMENTO
    )
    pasta = tmp_path / "destino" / "v1"
    pasta.mkdir(parents=True)

    gravar_manifesto(pasta, manifesto)

    assert ler_manifesto(pasta) == manifesto
    texto = (pasta / "manifesto.json").read_text(encoding="utf-8")
    assert "relatório" in texto


def test_listar_versoes_em_ordem(tmp_path: Path) -> None:
    """Só pastas com manifesto contam, da mais antiga à mais nova."""
    destino = tmp_path / "destino"
    for nome in ["2026-12-20_100000", "2026-12-19_090000"]:
        (destino / nome).mkdir(parents=True)
        gravar_manifesto(destino / nome, {"versao": nome})
    (destino / "pasta_qualquer").mkdir()

    assert listar_versoes(destino) == [
        "2026-12-19_090000",
        "2026-12-20_100000",
    ]
    assert ultimo_manifesto(destino) == {"versao": "2026-12-20_100000"}


def test_destino_inexistente_ou_vazio(tmp_path: Path) -> None:
    """Sem versões, a lista é vazia e não há último manifesto."""
    assert listar_versoes(tmp_path / "nao_existe") == []
    assert ultimo_manifesto(tmp_path) is None


def test_comparar_detecta_renomeado(origem: Path) -> None:
    """Mesmo hash em outro caminho vira renomeação, não novo e removido."""
    anterior = montar_retrato(origem)
    (origem / "notas.txt").rename(origem / "documentos" / "notas.txt")

    diferencas = comparar(anterior, montar_retrato(origem))

    assert diferencas.renomeados == [
        ("notas.txt", "documentos/notas.txt")
    ]
    assert diferencas.novos == []
    assert diferencas.removidos == []
    assert diferencas.para_copiar() == []
    assert diferencas.houve_mudanca()


def test_renomeado_e_alterado_vira_novo_e_removido(origem: Path) -> None:
    """Se o conteúdo também mudou, não há como saber que é o mesmo."""
    anterior = montar_retrato(origem)
    (origem / "notas.txt").unlink()
    (origem / "outras.txt").write_text("outro texto", encoding="utf-8")

    diferencas = comparar(anterior, montar_retrato(origem))

    assert diferencas.renomeados == []
    assert diferencas.novos == ["outras.txt"]
    assert diferencas.removidos == ["notas.txt"]


def test_cada_removido_forma_um_par_so(tmp_path: Path) -> None:
    """Duas cópias novas de um removido: só uma conta como renomeação."""
    anterior = {"a.txt": {"hash": "h1"}}
    atual = {"b.txt": {"hash": "h1"}, "c.txt": {"hash": "h1"}}

    diferencas = comparar(anterior, atual)

    assert diferencas.renomeados == [("a.txt", "b.txt")]
    assert diferencas.novos == ["c.txt"]


def test_manifesto_de_renomeado_aponta_para_o_nome_antigo(
    origem: Path,
) -> None:
    """O renomeado continua guardado com o caminho e a versão antigos."""
    retrato1 = montar_retrato(origem)
    manifesto1 = montar_manifesto(
        "v1", retrato1, None, comparar({}, retrato1), MOMENTO
    )
    (origem / "notas.txt").rename(origem / "nota-final.txt")
    retrato2 = montar_retrato(origem)
    diferencas = comparar(retrato1, retrato2)

    manifesto2 = montar_manifesto(
        "v2", retrato2, manifesto1, diferencas, MOMENTO
    )

    entrada = manifesto2["arquivos"]["nota-final.txt"]
    assert entrada["versao"] == "v1"
    assert entrada["guardado_como"] == "notas.txt"
    assert manifesto2["renomeados"] == [
        {"de": "notas.txt", "para": "nota-final.txt"}
    ]
    inalterado = manifesto2["arquivos"]["documentos/dados.bin"]
    assert "guardado_como" not in inalterado
