from spade.message import Message
from spade.template import Template

LABIRINTO_JID = "labirinto@localhost"
PAI_JID = "pai@localhost"
FILHO_JID = "filho@localhost"
SENHA = "senha123"


def criar_mensagem(destino, performative, body):
    msg = Message(to=str(destino))
    msg.set_metadata("performative", performative)
    msg.body = body
    return msg


def criar_template(performative=None, sender=None, body=None):
    template = Template()

    if performative:
        template.set_metadata("performative", performative)

    if sender:
        template.sender = sender

    if body is not None:
        template.body = body

    return template
