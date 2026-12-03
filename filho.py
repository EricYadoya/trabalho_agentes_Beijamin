from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, FSMBehaviour, State

from comum import LABIRINTO_JID, PAI_JID, criar_mensagem, criar_template


class MoverFilho(State):

    async def run(self):
        ag = self.agent

        if ag.indice >= len(ag.caminho):
            self.set_next_state("AVISAR")
            return

        direcao = ag.caminho[ag.indice]

        await self.send(criar_mensagem(LABIRINTO_JID, "subscribe", direcao))
        resposta = await self.receive(timeout=10)

        if not resposta:
            print("Filho: sem resposta do Labirinto.")
            return

        if resposta.body == "ok":
            ag.indice += 1
            print(f"Filho: andei ({direcao}) [{ag.indice}/{len(ag.caminho)}]")
            self.set_next_state("MOVER")
        else:
            print(f"Filho: Labirinto recusou '{direcao}'. Rota inválida.")


class AvisarPai(State):

    async def run(self):
        print("Filho: Cheguei na saída!")
        await self.send(criar_mensagem(PAI_JID, "inform", "Cheguei!"))


class Filho(Agent):

    async def setup(self):
        self.caminho = []
        self.indice = 0

        self.add_behaviour(
            self.ReceberCaminho(),
            criar_template("propose", sender=PAI_JID),
        )

    class ReceberCaminho(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=10)
            if not msg:
                return

            print(f"Filho: Recebi a rota [{msg.body}]. Iniciando percurso...")
            self.agent.caminho = [d for d in (msg.body or "").split(",") if d]
            self.agent.indice = 0

            fsm = FSMBehaviour()
            fsm.add_state("MOVER", MoverFilho(), initial=True)
            fsm.add_state("AVISAR", AvisarPai())

            fsm.add_transition("MOVER", "MOVER")
            fsm.add_transition("MOVER", "AVISAR")

            self.agent.add_behaviour(fsm, criar_template(sender=LABIRINTO_JID))
