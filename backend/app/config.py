from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./certichain.db"
    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 120

    chain_rpc_url: str = "http://127.0.0.1:8545"
    chain_owner_private_key: str = ""
    contract_address: str = ""
    contract_abi_path: str = "../contracts/artifacts/contracts/DiplomaRegistry.sol/DiplomaRegistry.json"

    fernet_key: str = ""
    share_token_hours: int = 24

    llm_enabled: bool = True
    ollama_url: str = "http://127.0.0.1:11434"
    llm_model: str = "llama3.2:3b"
    embed_model: str = "nomic-embed-text"


settings = Settings()