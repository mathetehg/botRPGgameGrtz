# ta funcionando :D

from __future__ import annotations

import os
import random
import sys
import unicodedata
import unittest
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

import discord
from discord.ext import commands

# ============================================================================
# CONFIGURAÇÃO
# ============================================================================

# Alternativa mais segura: deixe assim e defina a variável DISCORD_TOKEN.
TOKEN = os.getenv("DISCORD_TOKEN") or "token"

# O que vem antes de cada comando, por exemplo: &criar
PREFIXO = "&"

# ============================================================================
# CATÁLOGO: o conteúdo do jogo em forma de dados.
# Para criar classes, raças, monstros, armas ou magias, mexa só aqui.
# ============================================================================

CLASSES = {
    "guerreiro": {
        "nome": "Guerreiro", "vida": 120, "mana": 0,
        "ataque": 12, "defesa": 8, "magia": False,
    },
    "mago": {
        "nome": "Mago", "vida": 80, "mana": 60,
        "ataque": 6, "defesa": 3, "magia": True,
    },
}

RACAS = {
    "humano": {
        "nome": "Humano", "vida": 10, "mana": 10,
        "ataque": 1, "defesa": 1,
    },
    "elfo": {
        "nome": "Elfo", "vida": 0, "mana": 30,
        "ataque": 2, "defesa": 0,
    },
    "anao": {
        "nome": "Anão", "vida": 25, "mana": 0,
        "ataque": 0, "defesa": 3,
    },
}

MONSTROS = [
    {
        "nome": "Goblin", "vida": 30, "ataque": 5, "defesa": 1,
        "xp": 25, "nivel_minimo": 1,
    },
    {
        "nome": "Lobo", "vida": 45, "ataque": 9, "defesa": 2,
        "xp": 40, "nivel_minimo": 2,
    },
    {
        "nome": "Urso", "vida": 60, "ataque": 10, "defesa": 5,
        "xp": 55, "nivel_minimo": 4,
    },  
    {
        "nome": "Orc", "vida": 70, "ataque": 12, "defesa": 4,
        "xp": 70, "nivel_minimo": 5,
    },
    {
        "nome": "Diabo", "vida": 500, "ataque": 50, "defesa": 30,
        "xp": 2000, "nivel_minimo": 40,
    }
]

ARMAS = [ #fazer sistema de raridade dps
    {"nome": "Adaga", "dano": 2}, #comum
    {"nome": "Espada", "dano": 3}, #comum
    {"nome": "Espada Longa", "dano": 5}, #comum
    {"nome": "Machado de Guerra", "dano": 8}, #raro
    {"nome": "Alabarda", "dano": 10}, #raro
    {"nome": "Alabarda de Trovões", "dano": 20}, # lendario
]

# O dano da magia é o ataque × multiplicador, menos a defesa do alvo.
MAGIA = {"nome": "Bola de Fogo", "custo": 10, "multiplicador": 2.5}

# ============================================================================
# ERROS
# ============================================================================


class ErroDeJogo(Exception):
    #Erro esperado das regras, como uma ação fora de hora.
    #A mensagem deste erro é mostrada diretamente ao jogador.

# ============================================================================
# PERSONAGEM: atributos, mana, XP, níveis e armas
# ============================================================================

XP_POR_NIVEL = 100  # XP para subir = nível atual × este valor
BONUS_POR_NIVEL = {"vida": 10, "mana": 5, "ataque": 2, "defesa": 1}


@dataclass
class Arma:
    nome: str
    dano: int


@dataclass
class Personagem:
    nome: str
    classe: str
    raca: str
    vida_max: int
    mana_max: int
    ataque: int
    defesa: int
    magia: bool = False
    nivel: int = 1
    xp: int = 0
    arma: Optional[Arma] = None
    vida: int = field(init=False)
    mana: int = field(init=False)

    def __post_init__(self) -> None:
        self.descansar()

    def ataque_total(self) -> int:
        #Ataque base somado ao dano da arma equipada.#
        return self.ataque + (self.arma.dano if self.arma else 0)

    def esta_vivo(self) -> bool:
        return self.vida > 0

    def receber_dano(self, dano: int) -> None:
        self.vida = max(0, self.vida - dano)

    def gastar_mana(self, custo: int) -> None:
        if self.mana < custo:
            raise ErroDeJogo(
                f"Mana insuficiente: você tem {self.mana} e "
                f"precisa de {custo}."
            )
        self.mana -= custo

    def descansar(self) -> None:
        self.vida = self.vida_max
        self.mana = self.mana_max

    def xp_para_proximo_nivel(self) -> int:
        return self.nivel * XP_POR_NIVEL

    def ganhar_xp(self, quantidade: int) -> int:
        #Soma XP e devolve quantos níveis o personagem subiu.#
        self.xp += quantidade
        niveis_ganhos = 0
        while self.xp >= self.xp_para_proximo_nivel():
            self.xp -= self.xp_para_proximo_nivel()
            self._subir_de_nivel()
            niveis_ganhos += 1
        return niveis_ganhos

    def equipar_se_melhor(self, arma: Arma) -> bool:
        #Equipa a arma apenas se ela causar mais dano que a atual.#
        if self.arma is None or arma.dano > self.arma.dano:
            self.arma = arma
            return True
        return False

    def _subir_de_nivel(self) -> None:
        self.nivel += 1
        self.vida_max += BONUS_POR_NIVEL["vida"]
        self.mana_max += BONUS_POR_NIVEL["mana"]
        self.ataque += BONUS_POR_NIVEL["ataque"]
        self.defesa += BONUS_POR_NIVEL["defesa"]
        self.descansar()


def criar_personagem(nome: str, classe: str, raca: str) -> Personagem:
    #Monta o personagem somando os atributos da classe e da raça.#
    dados_classe = CLASSES.get(_normalizar(classe))
    dados_raca = RACAS.get(_normalizar(raca))
    if dados_classe is None:
        opcoes = _nomes(CLASSES)
        raise ErroDeJogo(f"Classe inválida. Escolha entre: {opcoes}.")
    if dados_raca is None:
        opcoes = _nomes(RACAS)
        raise ErroDeJogo(f"Raça inválida. Escolha entre: {opcoes}.")
    return Personagem(
        nome=nome,
        classe=dados_classe["nome"],
        raca=dados_raca["nome"],
        vida_max=dados_classe["vida"] + dados_raca["vida"],
        mana_max=dados_classe["mana"] + dados_raca["mana"],
        ataque=dados_classe["ataque"] + dados_raca["ataque"],
        defesa=dados_classe["defesa"] + dados_raca["defesa"],
        magia=dados_classe["magia"],
    )


def _nomes(catalogo: dict) -> str:
    return ", ".join(dados["nome"] for dados in catalogo.values())


def _normalizar(texto: str) -> str:
    #Deixa tudo minúsculo e sem acento: 'Anão' vira 'anao'.#
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = sem_acento.encode("ascii", "ignore").decode("ascii")
    return sem_acento.strip().lower()


# ============================================================================
# COMBATE: monstros e batalhas por turnos
# ============================================================================

CHANCE_FUGA = 0.5
CHANCE_ARMA = 0.3  # chance de achar uma arma ao vencer, talvez eu ajsute melhor dps


@dataclass
class Monstro:
    nome: str
    vida: int
    ataque: int
    defesa: int
    xp: int
    nivel_minimo: int = 1

    def esta_vivo(self) -> bool:
        return self.vida > 0

    def receber_dano(self, dano: int) -> None:
        self.vida = max(0, self.vida - dano)


def sortear_monstro(nivel: int, rng: random.Random) -> Monstro:
    #Escolhe um monstro que o nível do jogador já permite enfrentar.#
    disponiveis = [
        dados for dados in MONSTROS if dados["nivel_minimo"] <= nivel
    ]
    return Monstro(**rng.choice(disponiveis))


def calcular_dano(ataque: int, defesa: int, multiplicador: int = 1) -> int:
    #Ataque × multiplicador − defesa, com mínimo de 1.#
    return max(1, ataque * multiplicador - defesa)


class Batalha:
    #Uma luta entre o jogador e um monstro.

    #Cada ação do jogador é um turno; depois dele, o monstro revida.
    

    def __init__(
        self,
        jogador: Personagem,
        monstro: Monstro,
        rng: Optional[random.Random] = None,
    ) -> None:
        self.jogador = jogador
        self.monstro = monstro
        self.rng = rng if rng is not None else random.Random()
        self.encerrada = False
        self.resultado: Optional[str] = None  # vitoria, derrota ou fuga

    def atacar(self) -> List[str]:
        self._garantir_em_andamento()
        dano = calcular_dano(self.jogador.ataque_total(), self.monstro.defesa)
        self.monstro.receber_dano(dano)
        linhas = [
            f"⚔️ {self.jogador.nome} causa {dano} de dano "
            f"em {self.monstro.nome}."
        ]
        return self._depois_do_golpe(linhas)

    def usar_magia(self) -> List[str]:
        self._garantir_em_andamento()
        if not self.jogador.magia:
            raise ErroDeJogo("Sua classe não sabe usar magia.")
        self.jogador.gastar_mana(MAGIA["custo"])
        dano = calcular_dano(
            self.jogador.ataque_total(),
            self.monstro.defesa,
            MAGIA["multiplicador"],
        )
        self.monstro.receber_dano(dano)
        linhas = [
            f"✨ {self.jogador.nome} lança {MAGIA['nome']} e causa "
            f"{dano} de dano em {self.monstro.nome}."
        ]
        return self._depois_do_golpe(linhas)

    def fugir(self) -> List[str]:
        self._garantir_em_andamento()
        if self.rng.random() < CHANCE_FUGA:
            self._encerrar("fuga")
            return [f"🏃 {self.jogador.nome} fugiu da batalha!"]
        linhas = [f"💨 {self.jogador.nome} tentou fugir, mas não conseguiu!"]
        return self._contra_ataque(linhas)

    def _depois_do_golpe(self, linhas: List[str]) -> List[str]:
        if not self.monstro.esta_vivo():
            return linhas + self._vitoria()
        return self._contra_ataque(linhas)

    def _contra_ataque(self, linhas: List[str]) -> List[str]:
        dano = calcular_dano(self.monstro.ataque, self.jogador.defesa)
        self.jogador.receber_dano(dano)
        linhas.append(
            f"🐾 {self.monstro.nome} causa {dano} de dano em "
            f"{self.jogador.nome}. "
            f"Vida: {self.jogador.vida}/{self.jogador.vida_max}"
        )
        if not self.jogador.esta_vivo():
            return linhas + self._derrota()
        return linhas

    def _vitoria(self) -> List[str]:
        self._encerrar("vitoria")
        linhas = [
            f"🏆 Você venceu {self.monstro.nome}! "
            f"+{self.monstro.xp} XP."
        ]
        if self.jogador.ganhar_xp(self.monstro.xp):
            linhas.append(
                f"🎉 {self.jogador.nome} subiu para o nível "
                f"{self.jogador.nivel}! Vida e mana restauradas."
            )
        if self.rng.random() < CHANCE_ARMA:
            linhas.append(self._encontrar_arma())
        return linhas

    def _encontrar_arma(self) -> str:
        arma = Arma(**self.rng.choice(ARMAS))
        if self.jogador.equipar_se_melhor(arma):
            return f"🗡️ Você encontrou {arma.nome} e a equipou!"
        return (
            f"🗡️ Você encontrou {arma.nome}, "
            "mas sua arma atual é melhor."
        )

    def _derrota(self) -> List[str]:
        self._encerrar("derrota")
        self.jogador.descansar()
        return [
            f"💀 {self.jogador.nome} foi derrotado por "
            f"{self.monstro.nome}. Você acorda na vila, recuperado."
        ]

    def _encerrar(self, resultado: str) -> None:
        self.encerrada = True
        self.resultado = resultado

    def _garantir_em_andamento(self) -> None:
        if self.encerrada:
            raise ErroDeJogo("Esta batalha já terminou.")


# ============================================================================
# JOGO: guarda os personagens e as batalhas de cada jogador
# ============================================================================


class Jogo:
    #Recebe ações pelo id do jogador e devolve linhas de texto.

    #No Discord, o id do jogador é o id do usuário. Tudo fica na
    #memória: ao reiniciar o bot, os personagens são perdidos.
    

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self.rng = rng if rng is not None else random.Random()
        self.personagens: Dict[int, Personagem] = {}
        self.batalhas: Dict[int, Batalha] = {}

    def criar(
        self, jogador_id: int, nome: str, classe: str, raca: str
    ) -> List[str]:
        if jogador_id in self.personagens:
            raise ErroDeJogo("Você já tem um personagem.")
        personagem = criar_personagem(nome, classe, raca)
        self.personagens[jogador_id] = personagem
        return [
            f"✅ {nome} ({personagem.classe} {personagem.raca}) "
            "entrou no mundo!",
            f"Use {PREFIXO}explorar para encontrar um monstro.",
        ]

    def perfil(self, jogador_id: int) -> List[str]:
        p = self._personagem(jogador_id)
        arma = p.arma.nome if p.arma else "nenhuma"
        return [
            f"📜 **{p.nome}**: {p.classe} {p.raca}, nível {p.nivel}",
            f"XP: {p.xp}/{p.xp_para_proximo_nivel()}",
            f"❤️ Vida: {p.vida}/{p.vida_max}",
            f"🔮 Mana: {p.mana}/{p.mana_max}",
            f"⚔️ Ataque: {p.ataque_total()} | 🛡️ Defesa: {p.defesa}",
            f"🗡️ Arma: {arma}",
        ]

    def explorar(self, jogador_id: int) -> List[str]:
        jogador = self._personagem(jogador_id)
        if jogador_id in self.batalhas:
            raise ErroDeJogo(
                "Você já está em uma batalha! Use "
                f"{PREFIXO}atacar, {PREFIXO}magia ou {PREFIXO}fugir."
            )
        monstro = sortear_monstro(jogador.nivel, self.rng)
        self.batalhas[jogador_id] = Batalha(jogador, monstro, self.rng)
        return [
            f"👾 Um {monstro.nome} apareceu! Vida: {monstro.vida}",
            f"Escolha sua ação: {PREFIXO}atacar, {PREFIXO}magia ou "
            f"{PREFIXO}fugir.",
        ]

    def atacar(self, jogador_id: int) -> List[str]:
        return self._agir(jogador_id, lambda batalha: batalha.atacar())

    def magia(self, jogador_id: int) -> List[str]:
        return self._agir(jogador_id, lambda batalha: batalha.usar_magia())

    def fugir(self, jogador_id: int) -> List[str]:
        return self._agir(jogador_id, lambda batalha: batalha.fugir())

    def _agir(
        self, jogador_id: int, acao: Callable[[Batalha], List[str]]
    ) -> List[str]:
        batalha = self.batalhas.get(jogador_id)
        if batalha is None:
            raise ErroDeJogo(
                "Você não está em batalha. Use "
                f"{PREFIXO}explorar para encontrar um monstro."
            )
        linhas = acao(batalha)
        if batalha.encerrada:
            del self.batalhas[jogador_id]
        return linhas

    def _personagem(self, jogador_id: int) -> Personagem:
        personagem = self.personagens.get(jogador_id)
        if personagem is None:
            raise ErroDeJogo(
                "Você ainda não tem personagem. Use "
                f"{PREFIXO}criar <nome> <classe> <raça>."
            )
        return personagem


# ============================================================================
# DISCORD: recebe os comandos e repassa cada ação para o Jogo
# ============================================================================

intents = discord.Intents.default()
intents.message_content = True  # necessário para ler os comandos

bot = commands.Bot(
    command_prefix=PREFIXO,
    intents=intents,
    help_command=None,
)
jogo = Jogo()  # estado do jogo, guardado na memória (perde ao reiniciar o bot)


async def responder(
    ctx: commands.Context, acao: Callable[[], List[str]]
) -> None:
    #Executa uma ação do jogo e envia o resultado no canal.

    #Se a ação der um erro esperado, envia a mensagem desse erro.
    
    try:
        linhas = acao()
    except ErroDeJogo as erro:
        await ctx.send(f"❌ {erro}")
        return
    await ctx.send("\n".join(linhas))


@bot.event
async def on_ready() -> None:
    print(f"Bot conectado como {bot.user}")


@bot.event
async def on_command_error(
    ctx: commands.Context, erro: commands.CommandError
) -> None:
    if isinstance(erro, commands.CommandNotFound):
        return  # comando desconhecido: ignora em silêncio
    if isinstance(erro, commands.MissingRequiredArgument):
        await ctx.send(
            "Faltou alguma informação. Use "
            f"`{PREFIXO}ajuda` para ver o formato do comando."
        )
        return
    raise erro


@bot.command(name="criar")
async def criar(
    ctx: commands.Context, nome: str, classe: str, raca: str
) -> None:
    await responder(
        ctx, lambda: jogo.criar(ctx.author.id, nome, classe, raca)
    )


@bot.command(name="perfil")
async def perfil(ctx: commands.Context) -> None:
    await responder(ctx, lambda: jogo.perfil(ctx.author.id))


@bot.command(name="explorar")
async def explorar(ctx: commands.Context) -> None:
    await responder(ctx, lambda: jogo.explorar(ctx.author.id))


@bot.command(name="atacar")
async def atacar(ctx: commands.Context) -> None:
    await responder(ctx, lambda: jogo.atacar(ctx.author.id))


@bot.command(name="magia")
async def magia(ctx: commands.Context) -> None:
    await responder(ctx, lambda: jogo.magia(ctx.author.id))


@bot.command(name="fugir")
async def fugir(ctx: commands.Context) -> None:
    await responder(ctx, lambda: jogo.fugir(ctx.author.id))


@bot.command(name="ajuda")
async def ajuda(ctx: commands.Context) -> None:
    await ctx.send(
        "**Comandos**\n"
        f"`{PREFIXO}criar <nome> <classe> <raça>`: cria seu personagem "
        "(nome sem espaços)\n"
        f"Classes: {_nomes(CLASSES)} | Raças: {_nomes(RACAS)}\n"
        f"`{PREFIXO}perfil`, `{PREFIXO}explorar`, `{PREFIXO}atacar`, "
        f"`{PREFIXO}magia`, `{PREFIXO}fugir`"
    )


def token_configurado(token: str) -> bool:
    #Diz se há um token de verdade, e não o marcador de exemplo.#
    return bool(token) and token != "COLE_SEU_TOKEN_AQUI"


def main() -> None:
    if not token_configurado(TOKEN):
        raise SystemExit(
            "Falta o token do bot. Cole o token na linha TOKEN, no "
            "lugar de COLE_SEU_TOKEN_AQUI, ou defina a variável de "
            "ambiente DISCORD_TOKEN."
        )
    bot.run(TOKEN)


# ============================================================================
# TESTES DA LÓGICA DO JOGO (rode com: python bot_rpg.py --testes)
# ============================================================================


class RngFixo:
    #Dublê de random.Random com resultados fixos.

    #Serve para saber de antemão o que o acaso vai decidir.
    

    def __init__(self, valor_random: float, indice_escolha: int = 0) -> None:
        self.valor_random = valor_random
        self.indice_escolha = indice_escolha

    def random(self) -> float:
        return self.valor_random

    def choice(self, sequencia):
        return sequencia[self.indice_escolha]


def jogador_de_teste(**mudancas) -> Personagem:
    #Personagem com números simples, para as contas ficarem claras.

    #Vida 50, mana 20, ataque 10 e defesa 4.
    
    atributos = dict(
        nome="Ana", classe="Guerreiro", raca="Humano",
        vida_max=50, mana_max=20, ataque=10, defesa=4, magia=False,
    )
    atributos.update(mudancas)
    return Personagem(**atributos)


def goblin(**mudancas) -> Monstro:
    #Goblin com vida 30, ataque 6, defesa 1 e 25 de XP.#
    atributos = dict(nome="Goblin", vida=30, ataque=6, defesa=1, xp=25)
    atributos.update(mudancas)
    return Monstro(**atributos)


class CriarPersonagemTest(unittest.TestCase):
    def test_atributos_somam_classe_e_raca(self):
        ana = criar_personagem("Ana", "guerreiro", "humano")
        self.assertEqual(ana.vida_max, 130)  # 120 da classe + 10 da raça
        self.assertEqual(ana.ataque, 13)     # 12 da classe + 1 da raça
        self.assertEqual(ana.defesa, 9)      # 8 da classe + 1 da raça
        self.assertFalse(ana.magia)

    def test_aceita_maiusculas_e_acentos(self):
        lia = criar_personagem("Lia", "MAGO", "Anão")
        self.assertEqual(lia.classe, "Mago")
        self.assertEqual(lia.raca, "Anão")
        self.assertTrue(lia.magia)

    def test_classe_invalida_gera_erro_listando_as_opcoes(self):
        with self.assertRaises(ErroDeJogo) as contexto:
            criar_personagem("Ana", "bardo", "humano")
        self.assertIn("Guerreiro", str(contexto.exception))

    def test_raca_invalida_gera_erro(self):
        with self.assertRaises(ErroDeJogo):
            criar_personagem("Ana", "mago", "orc")


class PersonagemTest(unittest.TestCase):
    def test_ataque_total_soma_o_dano_da_arma(self):
        ana = jogador_de_teste(ataque=10, arma=Arma("Machado", 8))
        self.assertEqual(ana.ataque_total(), 18)

    def test_so_equipa_arma_que_causa_mais_dano(self):
        ana = jogador_de_teste()
        self.assertTrue(ana.equipar_se_melhor(Arma("Adaga", 2)))
        self.assertTrue(ana.equipar_se_melhor(Arma("Machado", 8)))
        self.assertFalse(ana.equipar_se_melhor(Arma("Adaga", 2)))
        self.assertEqual(ana.arma.nome, "Machado")

    def test_xp_suficiente_sobe_de_nivel_e_restaura_a_vida(self):
        ana = jogador_de_teste(vida_max=100)
        ana.receber_dano(60)
        niveis = ana.ganhar_xp(ana.xp_para_proximo_nivel())
        self.assertEqual(niveis, 1)
        self.assertEqual(ana.nivel, 2)
        self.assertGreater(ana.vida_max, 100)
        self.assertEqual(ana.vida, ana.vida_max)

    def test_xp_insuficiente_nao_sobe_de_nivel(self):
        ana = jogador_de_teste()
        niveis = ana.ganhar_xp(ana.xp_para_proximo_nivel() - 1)
        self.assertEqual(niveis, 0)
        self.assertEqual(ana.nivel, 1)

    def test_xp_excedente_conta_para_o_proximo_nivel(self):
        ana = jogador_de_teste()
        ana.ganhar_xp(ana.xp_para_proximo_nivel() + 30)
        self.assertEqual(ana.nivel, 2)
        self.assertEqual(ana.xp, 30)

    def test_gastar_mana_sem_saldo_gera_erro_sem_gastar(self):
        ana = jogador_de_teste(mana_max=5)
        with self.assertRaises(ErroDeJogo):
            ana.gastar_mana(6)
        self.assertEqual(ana.mana, 5)


class CalcularDanoTest(unittest.TestCase):
    def test_dano_e_ataque_menos_defesa(self):
        self.assertEqual(calcular_dano(ataque=10, defesa=3), 7)

    def test_dano_minimo_e_um(self):
        self.assertEqual(calcular_dano(ataque=2, defesa=10), 1)

    def test_multiplicador_age_sobre_o_ataque_antes_da_defesa(self):
        dano = calcular_dano(ataque=10, defesa=3, multiplicador=2)
        self.assertEqual(dano, 17)


class SortearMonstroTest(unittest.TestCase):
    def test_nivel_1_so_permite_monstros_de_nivel_1(self):
        # Escolhe sempre o último disponível. Se Lobo ou Orc estivessem
        # liberados, o resultado seria outro monstro.
        monstro = sortear_monstro(
            nivel=1, rng=RngFixo(0.0, indice_escolha=-1)
        )
        self.assertEqual(monstro.nome, "Goblin")

    def test_nivel_alto_libera_os_monstros_mais_fortes(self):
        monstro = sortear_monstro(
            nivel=4, rng=RngFixo(0.0, indice_escolha=-1)
        )
        self.assertEqual(monstro.nome, "Orc")


class BatalhaTest(unittest.TestCase):
    def test_ataque_causa_dano_e_o_monstro_revida(self):
        ana, gob = jogador_de_teste(), goblin()
        Batalha(ana, gob, RngFixo(0.99)).atacar()
        self.assertEqual(gob.vida, 21)  # 30 - (10 - 1)
        self.assertEqual(ana.vida, 48)  # 50 - (6 - 4)

    def test_monstro_derrotado_da_xp_e_nao_revida(self):
        ana, gob = jogador_de_teste(), goblin(vida=5)
        batalha = Batalha(ana, gob, RngFixo(0.99))
        batalha.atacar()
        self.assertTrue(batalha.encerrada)
        self.assertEqual(batalha.resultado, "vitoria")
        self.assertEqual(ana.xp, 25)
        self.assertEqual(ana.vida, 50)

    def test_nao_aceita_nova_acao_depois_do_fim(self):
        ana, gob = jogador_de_teste(), goblin(vida=5)
        batalha = Batalha(ana, gob, RngFixo(0.99))
        batalha.atacar()
        with self.assertRaises(ErroDeJogo):
            batalha.atacar()

    def test_derrota_encerra_a_batalha_e_restaura_o_jogador(self):
        ana = jogador_de_teste(defesa=0)
        ana.vida = 3
        batalha = Batalha(ana, goblin(ataque=10), RngFixo(0.99))
        batalha.atacar()  # o goblin revida com 10 de dano e derruba a Ana
        self.assertEqual(batalha.resultado, "derrota")
        self.assertEqual(ana.vida, 50)

    def test_magia_gasta_mana_e_causa_mais_dano_que_o_ataque(self):
        ana_magia = jogador_de_teste(magia=True, mana_max=20)
        gob_magia = goblin()
        ana_ataque = jogador_de_teste(magia=True, mana_max=20)
        gob_ataque = goblin()
        Batalha(ana_magia, gob_magia, RngFixo(0.99)).usar_magia()
        Batalha(ana_ataque, gob_ataque, RngFixo(0.99)).atacar()
        self.assertEqual(ana_magia.mana, 20 - MAGIA["custo"])
        self.assertLess(gob_magia.vida, gob_ataque.vida)

    def test_magia_sem_mana_gera_erro_e_nao_passa_o_turno(self):
        ana, gob = jogador_de_teste(magia=True, mana_max=0), goblin()
        batalha = Batalha(ana, gob, RngFixo(0.99))
        with self.assertRaises(ErroDeJogo):
            batalha.usar_magia()
        self.assertEqual(gob.vida, 30)
        self.assertEqual(ana.vida, 50)
        self.assertFalse(batalha.encerrada)

    def test_classe_sem_magia_nao_consegue_lancar(self):
        ana, gob = jogador_de_teste(magia=False, mana_max=50), goblin()
        with self.assertRaises(ErroDeJogo):
            Batalha(ana, gob, RngFixo(0.99)).usar_magia()
        self.assertEqual(ana.mana, 50)
        self.assertEqual(gob.vida, 30)

    def test_fugir_com_sucesso_encerra_sem_dano(self):
        ana = jogador_de_teste()
        batalha = Batalha(ana, goblin(), RngFixo(0.0))
        batalha.fugir()
        self.assertEqual(batalha.resultado, "fuga")
        self.assertEqual(ana.vida, 50)

    def test_fugir_sem_sucesso_faz_o_monstro_atacar(self):
        ana = jogador_de_teste()
        batalha = Batalha(ana, goblin(), RngFixo(0.99))
        batalha.fugir()
        self.assertFalse(batalha.encerrada)
        self.assertEqual(ana.vida, 48)

    def test_vitoria_pode_render_uma_arma_quando_o_sorteio_acerta(self):
        ana = jogador_de_teste()
        Batalha(ana, goblin(vida=5), RngFixo(0.0)).atacar()
        self.assertIsNotNone(ana.arma)

    def test_arma_encontrada_mais_fraca_nao_substitui_a_atual(self):
        ana = jogador_de_teste(arma=Arma("Machado de Guerra", 8))
        Batalha(ana, goblin(vida=5), RngFixo(0.0)).atacar()
        self.assertEqual(ana.arma.nome, "Machado de Guerra")

    def test_sem_sorte_no_sorteio_nao_ha_arma(self):
        ana = jogador_de_teste()
        Batalha(ana, goblin(vida=5), RngFixo(0.99)).atacar()
        self.assertIsNone(ana.arma)


class JogoTest(unittest.TestCase):
    def setUp(self):
        # Sem sorte: o monstro é sempre o primeiro disponível (Goblin)
        # e nada cai.
        self.jogo = Jogo(rng=RngFixo(0.99))

    def test_perfil_mostra_o_personagem_criado(self):
        self.jogo.criar(1, "Ana", "mago", "elfo")
        cabecalho = self.jogo.perfil(1)[0]
        self.assertIn("Ana", cabecalho)
        self.assertIn("Mago Elfo", cabecalho)

    def test_criar_com_dados_invalidos_nao_cria_personagem(self):
        with self.assertRaises(ErroDeJogo):
            self.jogo.criar(2, "Bob", "bardo", "humano")
        with self.assertRaises(ErroDeJogo):
            self.jogo.perfil(2)

    def test_nao_permite_dois_personagens_para_o_mesmo_jogador(self):
        self.jogo.criar(1, "Ana", "mago", "elfo")
        with self.assertRaises(ErroDeJogo):
            self.jogo.criar(1, "Bia", "guerreiro", "humano")

    def test_acoes_sem_personagem_ou_sem_batalha_geram_erro(self):
        with self.assertRaises(ErroDeJogo):
            self.jogo.explorar(1)
        self.jogo.criar(1, "Ana", "guerreiro", "humano")
        with self.assertRaises(ErroDeJogo):
            self.jogo.atacar(1)

    def test_nao_permite_explorar_durante_uma_batalha(self):
        self.jogo.criar(1, "Ana", "guerreiro", "humano")
        self.jogo.explorar(1)
        with self.assertRaises(ErroDeJogo):
            self.jogo.explorar(1)

    def test_guerreiro_nao_lanca_magia(self):
        self.jogo.criar(1, "Ana", "guerreiro", "humano")
        self.jogo.explorar(1)
        with self.assertRaises(ErroDeJogo):
            self.jogo.magia(1)

    def test_vencer_uma_batalha_da_xp_e_libera_nova_exploracao(self):
        self.jogo.criar(1, "Ana", "guerreiro", "humano")
        self.jogo.explorar(1)
        linhas = self._atacar_ate_vencer(1)
        self.assertTrue(any("Você venceu" in linha for linha in linhas))
        self.assertTrue(self.jogo.perfil(1)[1].startswith("XP: 25/"))
        self.jogo.explorar(1)  # não deve lançar erro

    def test_fugir_com_sucesso_libera_o_jogador_para_explorar_de_novo(self):
        jogo = Jogo(rng=RngFixo(0.0))  # random 0.0: a fuga dá certo
        jogo.criar(1, "Ana", "guerreiro", "humano")
        jogo.explorar(1)
        jogo.fugir(1)
        with self.assertRaises(ErroDeJogo):
            jogo.atacar(1)
        jogo.explorar(1)  # não deve lançar erro

    def _atacar_ate_vencer(self, jogador_id, limite=50):
        for _ in range(limite):
            linhas = self.jogo.atacar(jogador_id)
            if any("Você venceu" in linha for linha in linhas):
                return linhas
        self.fail("A batalha não terminou dentro do limite de turnos.")


class DicasDeComandoTest(unittest.TestCase):
    def test_dicas_de_comando_usam_o_prefixo_configurado(self):
        jogo = Jogo(rng=RngFixo(0.99))
        with self.assertRaises(ErroDeJogo) as sem_personagem:
            jogo.explorar(1)
        self.assertIn(PREFIXO + "criar", str(sem_personagem.exception))

        jogo.criar(1, "Ana", "guerreiro", "humano")
        jogo.explorar(1)
        with self.assertRaises(ErroDeJogo) as em_batalha:
            jogo.explorar(1)
        self.assertIn(PREFIXO + "atacar", str(em_batalha.exception))


class TokenTest(unittest.TestCase):
    def test_token_colado_no_lugar_do_marcador_e_aceito(self):
        self.assertTrue(token_configurado("token-de-teste"))

    def test_marcador_ou_texto_vazio_sao_recusados(self):
        self.assertFalse(token_configurado("COLE_SEU_TOKEN_AQUI"))
        self.assertFalse(token_configurado(""))


# ============================================================================
# INÍCIO DO PROGRAMA
# ============================================================================

if __name__ == "__main__":
    if "--testes" in sys.argv:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        main()

#obrigado ao meu amigo jay e gustavo
