"""Couche LLM.

Pas de ré-export ici : importer ce package ne doit pas charger LangChain,
Pydantic AI ni LangSmith. Cela garde le démarrage de l'API rapide.
Importer explicitement `app.llm.models` ou `app.llm.tracing`.
"""
