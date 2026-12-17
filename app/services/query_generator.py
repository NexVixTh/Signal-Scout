from app.models.tables import Startup


def generate_queries(startup: Startup) -> list[str]:
    geography = startup.geography or "India"
    profile = (
        f"{startup.industry} {startup.subsector} {startup.business_model} "
        f"{geography} {startup.stage}"
    )
    queries = [
        f'"{startup.subsector}" investors {geography} venture capital portfolio',
        f'{geography} {startup.industry} VC investment thesis {startup.stage}',
        f'{geography} {startup.subsector} startup investors recent funding deals',
        f'venture capital funds investing in {startup.business_model} in {geography}',
        f'investors {startup.stage} funding {startup.target_raise or "startup funding"} in {geography}',
        f'{profile} venture capital {geography} portfolio investments',
    ]
    return list(dict.fromkeys(" ".join(query.split()) for query in queries))
