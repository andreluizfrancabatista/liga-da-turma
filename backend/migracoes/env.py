from alembic import context

from app.banco import obter_engine
from app.modelos import Base

with obter_engine().connect() as conexao:
    context.configure(connection=conexao, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
