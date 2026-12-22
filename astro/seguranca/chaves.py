"""CHAVES: guardadas no cofre de credenciais do Windows, nunca em arquivo."""
SERVICO = "Astro"


def ler(nome):
    import keyring
    from keyring.errors import KeyringError
    try:
        return keyring.get_password(SERVICO, nome) or ""
    except KeyringError:
        return ""


def salvar(nome, valor):
    import keyring
    keyring.set_password(SERVICO, nome, valor)


def apagar(nome):
    import keyring
    from keyring.errors import KeyringError
    try:
        keyring.delete_password(SERVICO, nome)
    except KeyringError:
        pass
