import asyncio
import spade

from comum import LABIRINTO_JID, PAI_JID, FILHO_JID, SENHA
from labirinto import Labirinto
from pai import Pai
from filho import Filho

TIMEOUT_EXECUCAO = 60 


async def main():
    lab = Labirinto(LABIRINTO_JID, SENHA)
    filho = Filho(FILHO_JID, SENHA)
    pai = Pai(PAI_JID, SENHA)

    try:
        print("1. Conectando Labirinto...")
        await lab.start(auto_register=True)

        print("2. Conectando Filho...")
        await filho.start(auto_register=True)

        await asyncio.sleep(1)

        print("3. Conectando Pai...")
        await pai.start(auto_register=True)

        try:
            await asyncio.wait_for(pai.terminou.wait(), timeout=TIMEOUT_EXECUCAO)
        except asyncio.TimeoutError:
            print(f"Timeout: nada concluído em {TIMEOUT_EXECUCAO}s.")

    finally:
        print("4. Encerrando agentes...")
        for agente in (pai, filho, lab):
            try:
                await agente.stop()
            except Exception as e:
                print(f"Erro ao encerrar {agente.jid}: {e}")


if __name__ == "__main__":
    spade.run(main())
