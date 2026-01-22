import click
from rich.console import Console
from rich.markdown import Markdown
from nyc_energy_agent.agent import EnergyAgent
from nyc_energy_agent.utils import format_bbl

console = Console()

@click.group()
def cli():
    """NYC Energy Agent CLI"""
    pass

@cli.command()
@click.option('--bbl', help='10-digit BBL of the building')
@click.option('--address', help='Address of the building')
@click.option('--ll84-file', help='Path to local LL84 CSV/Excel file')
@click.option('--ll87-file', help='Path to local LL87 CSV/Excel file')
@click.option('--app-id', help='NYC Geoclient App ID (V1)', envvar='NYC_GEO_APP_ID')
@click.option('--app-key', help='NYC Geoclient App Key (V1)', envvar='NYC_GEO_APP_KEY')
@click.option('--subscription-key', help='NYC Geoclient Subscription Key (V2)', envvar='NYC_GEO_SUBSCRIPTION_KEY')
@click.option('--output', '-o', help='Output file path (e.g. report.md)')
def analyze(bbl, address, ll84_file, ll87_file, app_id, app_key, subscription_key, output):
    """Analyze a building's energy profile and generate a roadmap."""
    
    if not bbl and not address:
        console.print("[red]Error: Must provide either --bbl or --address[/red]")
        return

    agent = EnergyAgent(ll84_file=ll84_file, ll87_file=ll87_file, app_id=app_id, app_key=app_key, subscription_key=subscription_key)
    profile = {}

    with console.status("[bold green]Agent is analyzing building data..."):
        if bbl:
            bbl = format_bbl(bbl)
            profile = agent.get_building_profile(bbl, 'bbl')
        elif address:
            profile = agent.get_building_profile(address, 'address')

    roadmap_md = agent.generate_roadmap(profile)
    
    if output:
        try:
            with open(output, 'w', encoding='utf-8') as f:
                f.write(roadmap_md)
            console.print(f"[bold green]Report successfully saved to: {output}[/bold green]")
        except Exception as e:
            console.print(f"[red]Error saving file: {e}[/red]")
    else:
        console.print("\n")
        console.print(Markdown(roadmap_md))
        console.print("\n")

if __name__ == '__main__':
    cli()
