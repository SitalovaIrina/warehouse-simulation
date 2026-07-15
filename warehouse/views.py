import json
import random
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import Resource, Pest, Poison, User, ActionLog, Weather
from .simulator import WarehouseSimulator

_simulator = None

def get_simulator():
    global _simulator
    if _simulator is None:
        if not User.objects.exists():
            User.objects.create(name='Менеджер склада', money=1000)
        if not Weather.objects.exists():
            Weather.objects.create()
        if not Resource.objects.exists():
            all_resources = [
                {'type': 'food', 'name': 'Продукты'},
                {'type': 'building', 'name': 'Стройматериалы'},
                {'type': 'furniture', 'name': 'Мебель'},
                {'type': 'textile', 'name': 'Текстиль'},
                {'type': 'metal', 'name': 'Металл'},
                {'type': 'paper', 'name': 'Бумага'},
                {'type': 'soap', 'name': 'Мыло'},
                {'type': 'chemical', 'name': 'Химикаты'},
                {'type': 'electronics', 'name': 'Электроника'},
            ]
            
            positions = [
                {'x': 15, 'y': 15},
                {'x': 35, 'y': 15},
                {'x': 55, 'y': 15},
                {'x': 75, 'y': 15},
                {'x': 15, 'y': 40},
                {'x': 35, 'y': 40},
                {'x': 55, 'y': 40},
                {'x': 75, 'y': 40},
                {'x': 15, 'y': 65},
                {'x': 35, 'y': 65},
                {'x': 55, 'y': 65},
                {'x': 75, 'y': 65},
            ]
            
            selected_resources = all_resources.copy()
            while len(selected_resources) < 12:
                selected_resources.append(random.choice(all_resources))
            
            random.shuffle(selected_resources)
            
            for i, pos in enumerate(positions):
                resource = selected_resources[i]
                quantity = random.randint(50, 150)
                
                Resource.objects.create(
                    name=f"{resource['name']}",
                    resource_type=resource['type'],
                    quantity=float(quantity),
                    max_quantity=float(quantity),
                    x=float(pos['x']),
                    y=float(pos['y']),
                    width=15,
                    height=15,
                    is_damaged=False,
                    damage_level=0.0
                )
        
        if not Poison.objects.exists():
            poisons = [
                {
                    'name': 'Ратицид', 
                    'type': 'chemical', 
                    'price': 150, 
                    'power': 999, 
                    'range': 30, 
                    'against': ['rat', 'mouse']
                },
                {
                    'name': 'Инсектицид', 
                    'type': 'chemical', 
                    'price': 100, 
                    'power': 999, 
                    'range': 25, 
                    'against': ['cockroach', 'moth', 'termite']
                },
                {
                    'name': 'Фумигатор', 
                    'type': 'physical', 
                    'price': 200, 
                    'power': 999, 
                    'range': 35, 
                    'against': ['termite', 'woodworm', 'cockroach']
                },
                {
                    'name': 'Спрей от плесени', 
                    'type': 'natural', 
                    'price': 80, 
                    'power': 999, 
                    'range': 20, 
                    'against': ['mold', 'fungus']
                },
            ]
            for p in poisons:
                Poison.objects.create(
                    name=p['name'],
                    poison_type=p['type'],
                    price=p['price'],
                    power=p['power'],
                    range_radius=p['range'],
                    quantity=10,
                    effective_against=p['against']
                )
        
        _simulator = WarehouseSimulator()
    return _simulator

def index(request):
    context = {
        'user': User.objects.first(),
        'resources': Resource.objects.all(),
        'poisons': Poison.objects.all(),
    }
    return render(request, 'warehouse/index.html', context)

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
def api_use_poison(request):
    data = json.loads(request.body)
    poison_id = data.get('poison_id')
    x = data.get('x', 50)
    y = data.get('y', 50)
    
    simulator = get_simulator()
    result = simulator.use_poison(poison_id, x, y)
    return JsonResponse(result)

@csrf_exempt
@require_http_methods(["POST"])
def api_reset(request):
    global _simulator
    _simulator = None
    
    Pest.objects.all().delete()
    ActionLog.objects.all().delete()
    Resource.objects.all().delete()
    Poison.objects.all().delete()
    
    user = User.objects.first()
    if user:
        user.money = 1000
        user.rental_income = 0
        user.save()
    
    get_simulator()
    
    return JsonResponse({'status': 'ok'})