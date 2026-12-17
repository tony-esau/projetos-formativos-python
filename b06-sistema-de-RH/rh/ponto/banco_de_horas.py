"""O banco de horas: batidas de ponto, horas trabalhadas, saldo e faltas.

Simplificações deste projeto: a jornada é a mesma todos os dias úteis
(segunda a sexta), feriados não entram na conta e não há turno que
atravesse a meia-noite.
"""

from collections.abc import Callable
from datetime import date, datetime, timedelta

from rh.excecoes import RegistroDePontoInvalido
from rh.pessoas.evento_historico import agora
from rh.ponto.registro_ponto import RegistroPonto, TipoRegistro

JORNADA_PADRAO = timedelta(hours=8)
DIAS_UTEIS = range(0, 5)          # weekday(): segunda é 0, sexta é 4

# Uma função que diz se a pessoa estava dispensada num dia (férias,
# afastamento). O BancoDeHoras não precisa saber o motivo.
Dispensa = Callable[[date], bool]


def nunca_dispensado(dia: date) -> bool:
    """A dispensa padrão: nenhum dia é dispensado."""

    return False


class BancoDeHoras:
    """As batidas de ponto de um funcionário e as contas sobre elas.

    O controle começa num dia (inicio): antes dele, não há como haver
    falta, porque a pessoa ainda não batia ponto no sistema.
    """

    def __init__(self, inicio: date, jornada: timedelta = JORNADA_PADRAO):
        """Começa sem batidas e sem faltas justificadas."""

        self._inicio = inicio
        self._jornada = jornada
        self._registros: list[RegistroPonto] = []
        self._justificativas: dict[date, str] = {}

    @property
    def inicio(self) -> date:
        """O primeiro dia em que o ponto é controlado."""

        return self._inicio

    @property
    def jornada(self) -> timedelta:
        """As horas esperadas num dia útil."""

        return self._jornada

    # ---------------- batidas ----------------
    def proximo_tipo(self) -> TipoRegistro:
        """ENTRADA se a última batida foi uma saída (ou não há nenhuma)."""

        if self._registros and \
                self._registros[-1].tipo is TipoRegistro.ENTRADA:
            return TipoRegistro.SAIDA
        return TipoRegistro.ENTRADA

    def registrar(self, quando: datetime | None = None) -> RegistroPonto:
        """Registra a próxima batida: entrada e saída se alternam."""

        quando = quando or agora()
        tipo = self.proximo_tipo()
        if quando > agora():
            raise RegistroDePontoInvalido("Não dá para bater ponto no "
                                          "futuro.")
        if quando.date() < self._inicio:
            raise RegistroDePontoInvalido(
                f"O controle de ponto começa em {self._inicio:%d/%m/%Y}.")
        if self._registros:
            ultimo = self._registros[-1]
            if quando <= ultimo.quando:
                raise RegistroDePontoInvalido(
                    f"A batida precisa ser depois da última "
                    f"({ultimo.quando:%d/%m/%Y %H:%M}).")
            if tipo is TipoRegistro.SAIDA and \
                    quando.date() != ultimo.quando.date():
                raise RegistroDePontoInvalido(
                    f"Ficou uma entrada sem saída em "
                    f"{ultimo.quando:%d/%m/%Y}. Peça ao RH para corrigir.")
        registro = RegistroPonto(quando, tipo)
        self._registros.append(registro)
        return registro

    def registros(self, dia: date | None = None) -> list[RegistroPonto]:
        """As batidas de um dia, ou todas, em ordem."""

        if dia is None:
            return list(self._registros)
        return [r for r in self._registros if r.quando.date() == dia]

    # ---------------- contas de um dia ----------------
    def horas_trabalhadas(self, dia: date) -> timedelta:
        """A soma dos intervalos entre cada entrada e a saída seguinte.

        Uma entrada ainda sem saída não conta.
        """

        batidas = self.registros(dia)
        # zip de uma lista com ela mesma deslocada forma os pares
        # (entrada, saída): [e1, s1, e2, s2] vira (e1, s1), (e2, s2).
        pares = zip(batidas[0::2], batidas[1::2])
        return sum((saida.quando - entrada.quando
                    for entrada, saida in pares), timedelta())

    def dia_util(self, dia: date) -> bool:
        """True de segunda a sexta."""

        return dia.weekday() in DIAS_UTEIS

    def horas_esperadas(self, dia: date,
                        dispensado: Dispensa = nunca_dispensado
                        ) -> timedelta:
        """A jornada num dia útil; zero em fim de semana, dispensa ou
        falta justificada.
        """

        if (not self.dia_util(dia) or dispensado(dia)
                or dia in self._justificativas):
            return timedelta()
        return self._jornada

    # ---------------- contas de um intervalo ----------------
    def _dias(self, inicio: date, fim: date) -> list[date]:
        """Os dias de inicio a fim, sem passar do começo do controle."""

        inicio = max(inicio, self._inicio)
        total = (fim - inicio).days + 1
        return [inicio + timedelta(days=n) for n in range(max(total, 0))]

    def faltas(self, inicio: date, fim: date,
               dispensado: Dispensa = nunca_dispensado) -> list[date]:
        """Dias em que a pessoa devia trabalhar e não bateu ponto."""

        return [dia for dia in self._dias(inicio, fim)
                if self.horas_esperadas(dia, dispensado)
                and not self.registros(dia)]

    def saldo(self, inicio: date, fim: date,
              dispensado: Dispensa = nunca_dispensado) -> timedelta:
        """Horas trabalhadas menos as esperadas, nos dias trabalhados.

        Os dias de falta ficam de fora: falta é descontada na folha, e
        não no banco de horas.
        """

        faltas = set(self.faltas(inicio, fim, dispensado))
        return sum((self.horas_trabalhadas(dia)
                    - self.horas_esperadas(dia, dispensado)
                    for dia in self._dias(inicio, fim)
                    if dia not in faltas), timedelta())

    # ---------------- justificativas ----------------
    def justificativas(self) -> dict[date, str]:
        """Uma cópia das faltas justificadas: dia → motivo."""

        return dict(self._justificativas)

    def justificar_falta(self, dia: date, motivo: str):
        """Justifica um dia sem batidas: ele deixa de contar como falta."""

        if not motivo or not motivo.strip():
            raise RegistroDePontoInvalido("Informe o motivo.")
        if self.registros(dia):
            raise RegistroDePontoInvalido(
                f"Em {dia:%d/%m/%Y} houve batidas: não é falta.")
        if not self.dia_util(dia) or dia < self._inicio:
            raise RegistroDePontoInvalido(
                f"{dia:%d/%m/%Y} não é um dia de trabalho controlado.")
        self._justificativas[dia] = motivo.strip()

    def _restaurar(self, inicio: date, registros: list[RegistroPonto],
                   justificativas: dict[date, str]):
        """Devolve o estado gravado num arquivo. Só o armazenamento usa.
        """

        self._inicio = inicio
        self._registros = list(registros)
        self._justificativas = dict(justificativas)
