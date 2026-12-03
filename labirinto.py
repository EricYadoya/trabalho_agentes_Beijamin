from spade.agent import Agent
from spade.behaviour import CyclicBehaviour

from comum import (
    LABIRINTO_JID, PAI_JID, FILHO_JID,
    criar_mensagem, criar_template,
)

POSICAO_INICIAL = (0, 0)


class Labirinto(Agent):

    async def setup(self):
        # 0 = livre, 1 = parede, 2 = início, 3 = objetivo
        self.mapa = [
            [2, 0, 0, 1, 0, 0, 0, 1, 0, 0],
            [1, 1, 0, 1, 0, 1, 0, 1, 0, 1],
            [0, 0, 0, 0, 0, 1, 0, 0, 0, 0],
            [0, 1, 1, 1, 1, 1, 1, 1, 1, 0],
            [0, 0, 0, 0, 1, 0, 0, 0, 1, 0],
            [1, 1, 1, 0, 1, 0, 1, 0, 1, 0],
            [0, 0, 0, 0, 0, 0, 1, 0, 0, 0],
            [0, 1, 1, 1, 1, 1, 1, 1, 1, 1],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [1, 1, 1, 1, 1, 1, 1, 1, 0, 3]
        ]

        # cada agente com sua posi 
        self.posicoes = {
            PAI_JID: POSICAO_INICIAL,
            FILHO_JID: POSICAO_INICIAL,
        }

        self.add_behaviour(
            self.ResponderCaminhos(),
            criar_template("request", body="caminhos"),
        )

        self.add_behaviour(
            self.ExecutarMovimento(),
            criar_template("subscribe"),
        )

        self.add_behaviour(
            self.VerificarObjetivo(),
            criar_template("query-if"),
        )

    @staticmethod
    def _remetente(msg):
        return str(msg.sender).split("/")[0]

    class ResponderCaminhos(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=10)
            if not msg:
                return

            remetente = self.agent._remetente(msg)
            if remetente not in self.agent.posicoes:
                print(f"Labirinto: remetente desconhecido ({remetente}), ignorando.")
                return

            direcoes = self.agent.caminhos_validos(remetente)
            await self.send(
                criar_mensagem(msg.sender, "inform", ",".join(direcoes))
            )

    class ExecutarMovimento(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=10)
            if not msg:
                return

            remetente = self.agent._remetente(msg)
            if remetente not in self.agent.posicoes:
                print(f"Labirinto: remetente desconhecido ({remetente}), ignorando.")
                return

            sucesso = self.agent.mover(remetente, msg.body)
            resultado = "ok" if sucesso else "nok"
            await self.send(criar_mensagem(msg.sender, "inform", resultado))

    class VerificarObjetivo(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=10)
            if not msg:
                return

            remetente = self.agent._remetente(msg)
            if remetente not in self.agent.posicoes:
                print(f"Labirinto: remetente desconhecido ({remetente}), ignorando.")
                return

            chegou = self.agent.eh_objetivo(remetente)
            performative = "inform-done" if chegou else "failure"
            await self.send(criar_mensagem(msg.sender, performative, ""))


    def caminhos_validos(self, agente):
        x, y = self.posicoes[agente]
        linhas = len(self.mapa)
        colunas = len(self.mapa[0])

        movimentos = {
            "C": (x - 1, y),
            "B": (x + 1, y),
            "E": (x, y - 1),
            "D": (x, y + 1),
        }

        validos = []
        for direcao, (nx, ny) in movimentos.items():
            if 0 <= nx < linhas and 0 <= ny < colunas:
                if self.mapa[nx][ny] != 1:
                    validos.append(direcao)

        return validos

    def mover(self, agente, direcao):
        if direcao not in self.caminhos_validos(agente):
            return False

        x, y = self.posicoes[agente]
        if direcao == "C": self.posicoes[agente] = (x - 1, y)
        elif direcao == "B": self.posicoes[agente] = (x + 1, y)
        elif direcao == "E": self.posicoes[agente] = (x, y - 1)
        elif direcao == "D": self.posicoes[agente] = (x, y + 1)

        print(f"Labirinto: {agente.split('@')[0]} moveu para {self.posicoes[agente]}")
        return True

    def eh_objetivo(self, agente):
        x, y = self.posicoes[agente]
        return self.mapa[x][y] == 3
