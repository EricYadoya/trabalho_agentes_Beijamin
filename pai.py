import asyncio

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, FSMBehaviour, State

from comum import LABIRINTO_JID, FILHO_JID, criar_mensagem, criar_template

MAX_FALHAS = 3  


class PedirCaminhos(State):
    async def run(self):
        ag = self.agent

        await self.send(criar_mensagem(LABIRINTO_JID, "request", "caminhos"))
        resposta = await self.receive(timeout=10)

        if not resposta:
            print("Pai: sem resposta do Labirinto, pedindo caminhos de novo...")
            self.set_next_state("CAMINHOS")
            return

        ag.opcoes = (resposta.body or "").split(",")
        ag.direcao, ag.voltando = ag.escolher_direcao(ag.opcoes)

        if ag.direcao:
            self.set_next_state("MOVER")
        else:
            ag.abortar("Não há caminho para o objetivo.")


class MoverPai(State):

    async def run(self):
        ag = self.agent

        await self.send(criar_mensagem(LABIRINTO_JID, "subscribe", ag.direcao))
        resposta = await self.receive(timeout=10)

        if not resposta:
            ag.abortar("sem resposta do Labirinto ao mover.")
            return

        if resposta.body == "ok":
            ag.falhas = 0
            ag.atualizar_posicao(ag.direcao)

            if ag.voltando:
                ag.caminho.pop()
                ag.voltando = False
                print(f"Pai: voltei ({ag.direcao}), pos={ag.pos_atual}")
                self.set_next_state("CAMINHOS")
            else:
                ag.caminho.append(ag.direcao)
                ag.visitados.add(ag.pos_atual)
                print(f"Pai: andei ({ag.direcao}), pos={ag.pos_atual}")
                self.set_next_state("OBJETIVO")

        else:
            ag.falhas += 1
            print(f"Pai: Labirinto recusou o movimento '{ag.direcao}'.")
            if ag.falhas >= MAX_FALHAS:
                ag.abortar("muitos movimentos recusados seguidos.")
                return
            self.set_next_state("CAMINHOS")


class ConsultarObjetivo(State):

    async def run(self):
        await self.send(criar_mensagem(LABIRINTO_JID, "query-if", "objetivo"))
        resposta = await self.receive(timeout=10)

        if not resposta:
            print("Pai: sem resposta ao query-if")
            self.set_next_state("OBJETIVO")
            return

        if resposta.get_metadata("performative") == "inform-done":
            self.set_next_state("PROPOR")
        else:
            self.set_next_state("CAMINHOS")


class ProporCaminho(State):

    async def run(self):
        caminho = ",".join(self.agent.caminho)
        print(f"Pai: Saída encontrada! Enviando rota ao Filho: {caminho}")

        await self.send(criar_mensagem(FILHO_JID, "propose", caminho))

        self.agent.add_behaviour(
            self.agent.ReceberChegada(),
            criar_template("inform", sender=FILHO_JID, body="Cheguei!"),
        )

class Pai(Agent):

    async def setup(self):
        self.caminho = []
        self.opcoes = []
        self.direcao = None
        self.voltando = False
        self.falhas = 0

        self.pos_atual = (0, 0)
        self.visitados = {(0, 0)}
        self.oposto = {"C": "B", "B": "C", "E": "D", "D": "E"}

        self.terminou = asyncio.Event()

        fsm = FSMBehaviour()
        fsm.add_state("CAMINHOS", PedirCaminhos(), initial=True)
        fsm.add_state("MOVER", MoverPai())
        fsm.add_state("OBJETIVO", ConsultarObjetivo())
        fsm.add_state("PROPOR", ProporCaminho())

        fsm.add_transition("CAMINHOS", "CAMINHOS")
        fsm.add_transition("CAMINHOS", "MOVER")
        fsm.add_transition("MOVER", "OBJETIVO")
        fsm.add_transition("MOVER", "CAMINHOS")
        fsm.add_transition("OBJETIVO", "OBJETIVO")
        fsm.add_transition("OBJETIVO", "CAMINHOS")
        fsm.add_transition("OBJETIVO", "PROPOR")

        self.add_behaviour(fsm, criar_template(sender=LABIRINTO_JID))
        
#       self.add_behaviour(
#           self.ReceberChegada(),
#           criar_template("inform", sender=FILHO_JID, body="Cheguei!"),
#       ) 

    class ReceberChegada(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=10)
            if msg:
                print("Pai: O Filho chegou ao destino!")
                self.agent.terminou.set()
                self.kill()

    def abortar(self, motivo):
        print(f"Pai: {motivo}")
        self.terminou.set()

    def calcular_coordenada(self, x, y, direcao):
        if direcao == "C": return x - 1, y
        if direcao == "B": return x + 1, y
        if direcao == "E": return x, y - 1
        if direcao == "D": return x, y + 1
        return x, y

    def atualizar_posicao(self, direcao):
        x, y = self.pos_atual
        self.pos_atual = self.calcular_coordenada(x, y, direcao)

    def escolher_direcao(self, opcoes):
        x, y = self.pos_atual

        #tenta um novo ( aprofundar)
        for d in opcoes:
            if d and self.calcular_coordenada(x, y, d) not in self.visitados:
                return d, False
        #pega da pilha
        if self.caminho:
            return self.oposto[self.caminho[-1]], True
        #não tem nada
        return None, False
