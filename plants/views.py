import json
import random
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import Environment, Plant, PlantSpecies, SoilGrid
from .simulator import PlantSimulator

_simulator = None

def get_simulator(env_id=1):
    global _simulator
    if _simulator is None or _simulator.environment.id != env_id:
        env, created = Environment.objects.get_or_create(
            id=env_id,
            defaults={
                'name': 'Основная среда',
                'width': 100,
                'height': 100,
                'global_light': 0.8,
                'water_replenishment': 0.5,
                'nutrient_replenishment': 0.4,
                'diffusion_rate': 0.1
            }
        )
        _simulator = PlantSimulator(env.id)
    return _simulator

def index(request):
    context = {
        'environment': get_simulator().environment,
        'species': PlantSpecies.objects.all()
    }
    return render(request, 'plants/index.html', context)

@csrf_exempt
@require_http_methods(["GET"])
def api_state(request):
    simulator = get_simulator()
    state = simulator.get_state()
    return JsonResponse(state)

@csrf_exempt
@require_http_methods(["POST"])
def api_step(request):
    simulator = get_simulator()
    result = simulator.step()
    return JsonResponse(result)

@csrf_exempt
@require_http_methods(["POST"])
def api_init(request):
    simulator = get_simulator()
    
    Plant.objects.filter().delete()
    
    species_list = [
        {'name': 'Дуб', 'plant_type': 'tree', 'letter': 'Д', 'color': '#2e8b57', 'growth_rate': 0.8, 'max_radius': 15.0, 'max_height': 10.0, 'shade_tolerant': False, 'aggressiveness': 1.2, 'light_opt': 0.6, 'light_tolerance': 0.3, 'k_water': 3.0, 'k_nutrients': 3.0, 'seed_probability': 0.05, 'seed_radius': 8.0},
        {'name': 'Сосна', 'plant_type': 'tree', 'letter': 'С', 'color': '#228b22', 'growth_rate': 0.9, 'max_radius': 12.0, 'max_height': 12.0, 'shade_tolerant': False, 'aggressiveness': 1.0, 'light_opt': 0.7, 'light_tolerance': 0.2, 'k_water': 2.5, 'k_nutrients': 2.5, 'seed_probability': 0.04, 'seed_radius': 7.0},
        {'name': 'Клён', 'plant_type': 'tree', 'letter': 'К', 'color': '#d2691e', 'growth_rate': 1.0, 'max_radius': 13.0, 'max_height': 9.0, 'shade_tolerant': False, 'aggressiveness': 1.1, 'light_opt': 0.5, 'light_tolerance': 0.3, 'k_water': 3.5, 'k_nutrients': 3.0, 'seed_probability': 0.06, 'seed_radius': 9.0},
        {'name': 'Берёза', 'plant_type': 'tree', 'letter': 'Б', 'color': '#deb887', 'growth_rate': 1.1, 'max_radius': 10.0, 'max_height': 8.0, 'shade_tolerant': False, 'aggressiveness': 0.9, 'light_opt': 0.7, 'light_tolerance': 0.2, 'k_water': 2.0, 'k_nutrients': 2.0, 'seed_probability': 0.07, 'seed_radius': 10.0},
        {'name': 'Орешник', 'plant_type': 'shrub', 'letter': 'О', 'color': '#8B7D3C', 'growth_rate': 0.9, 'max_radius': 8.0, 'max_height': 5.0, 'shade_tolerant': True, 'aggressiveness': 1.0, 'light_opt': 0.3, 'light_tolerance': 0.4, 'k_water': 4.0, 'k_nutrients': 4.0, 'seed_probability': 0.08, 'seed_radius': 5.0},
        {'name': 'Папоротник', 'plant_type': 'grass', 'letter': 'П', 'color': '#3CB371', 'growth_rate': 0.8, 'max_radius': 6.0, 'max_height': 3.0, 'shade_tolerant': True, 'aggressiveness': 0.8, 'light_opt': 0.2, 'light_tolerance': 0.5, 'k_water': 5.0, 'k_nutrients': 5.0, 'seed_probability': 0.1, 'seed_radius': 3.0},
        {'name': 'Трава', 'plant_type': 'grass', 'letter': 'Т', 'color': '#32cd32', 'growth_rate': 1.2, 'max_radius': 5.0, 'max_height': 2.0, 'shade_tolerant': False, 'aggressiveness': 0.7, 'light_opt': 0.8, 'light_tolerance': 0.2, 'k_water': 2.0, 'k_nutrients': 2.0, 'seed_probability': 0.12, 'seed_radius': 4.0},
        {'name': 'Ель', 'plant_type': 'tree', 'letter': 'Е', 'color': '#006400', 'growth_rate': 0.7, 'max_radius': 12.0, 'max_height': 14.0, 'shade_tolerant': True, 'aggressiveness': 0.8, 'light_opt': 0.4, 'light_tolerance': 0.3, 'k_water': 3.0, 'k_nutrients': 3.0, 'seed_probability': 0.03, 'seed_radius': 6.0},
    ]
    
    for sp_data in species_list:
        species, created = PlantSpecies.objects.get_or_create(
            name=sp_data['name'],
            defaults={
                'plant_type': sp_data['plant_type'],
                'letter': sp_data['letter'],
                'color': sp_data['color'],
                'growth_rate': sp_data['growth_rate'],
                'max_radius': sp_data['max_radius'],
                'max_height': sp_data['max_height'],
                'shade_tolerant': sp_data['shade_tolerant'],
                'aggressiveness': sp_data['aggressiveness'],
                'light_opt': sp_data['light_opt'],
                'light_tolerance': sp_data['light_tolerance'],
                'k_water': sp_data['k_water'],
                'k_nutrients': sp_data['k_nutrients'],
                'seed_probability': sp_data['seed_probability'],
                'seed_radius': sp_data['seed_radius'],
            }
        )
        if not created:
            species.plant_type = sp_data['plant_type']
            species.letter = sp_data['letter']
            species.color = sp_data['color']
            species.growth_rate = sp_data['growth_rate']
            species.max_radius = sp_data['max_radius']
            species.max_height = sp_data['max_height']
            species.shade_tolerant = sp_data['shade_tolerant']
            species.aggressiveness = sp_data['aggressiveness']
            species.light_opt = sp_data['light_opt']
            species.light_tolerance = sp_data['light_tolerance']
            species.k_water = sp_data['k_water']
            species.k_nutrients = sp_data['k_nutrients']
            species.seed_probability = sp_data['seed_probability']
            species.seed_radius = sp_data['seed_radius']
            species.save()
    
    species = PlantSpecies.objects.all()
    
    for _ in range(25):
        sp = random.choice(species)
        x = random.uniform(5, 95)
        y = random.uniform(5, 95)
        
        Plant.objects.create(
            species=sp,
            x=x, y=y,
            radius=random.uniform(0.5, 2.0),
            height=random.uniform(0.2, 1.0),
            alive=True,
            energy=random.uniform(30, 80),
            age=0,
            current_water=100.0,
            current_nutrients=100.0,
            current_light=1.0,
            hunger_days=0,
            is_dying=False
        )
    
    global _simulator
    _simulator = PlantSimulator(simulator.environment.id)
    
    return JsonResponse({
        'status': 'ok', 
        'plants_count': Plant.objects.filter(alive=True).count(),
        'species_count': PlantSpecies.objects.count()
    })

@csrf_exempt
@require_http_methods(["POST"])
def api_reset(request):
    global _simulator
    _simulator = None
    
    Plant.objects.all().delete()
    SoilGrid.objects.all().delete()
    
    env, _ = Environment.objects.get_or_create(id=1)
    env.step = 0
    env.rain_active = False
    env.rain_has_occurred = False
    env.save()
    
    return JsonResponse({'status': 'ok'})

@csrf_exempt
@require_http_methods(["POST"])
def api_add_plant(request):
    data = json.loads(request.body)
    
    species_id = data.get('species_id')
    x = data.get('x', 50)
    y = data.get('y', 50)
    
    species = PlantSpecies.objects.get(id=species_id)
    plant = Plant.objects.create(
        species=species,
        x=x, y=y,
        radius=1.0,
        height=0.5,
        alive=True,
        energy=50.0,
        age=0,
        current_water=100.0,
        current_nutrients=100.0,
        current_light=1.0,
        hunger_days=0,
        is_dying=False
    )
    
    return JsonResponse({'id': plant.id, 'status': 'ok'})

@csrf_exempt
@require_http_methods(["GET"])
def api_species(request):
    species = PlantSpecies.objects.all().values(
        'id', 'name', 'color', 'plant_type', 'letter', 'shade_tolerant'
    )
    return JsonResponse(list(species), safe=False)