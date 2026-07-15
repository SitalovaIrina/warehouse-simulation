import math
import random
from .models import Resource, Pest, Poison, User, ActionLog, Weather

class WarehouseSimulator:
    def __init__(self):
        self.user = User.objects.first()
        self.weather = Weather.objects.first()
        self.resources = list(Resource.objects.all())
        self.pests = list(Pest.objects.filter(is_alive=True))
        self.poisons = list(Poison.objects.all())
        self.step_count = 0
        self.pest_spawn_counter = 0
    
    def step(self):
        self.step_count += 1
        self.pest_spawn_counter += 1
        
        self._update_weather()
        self._reproduce_pests()
        self._damage_resources()
        self._check_new_pests()
        self._collect_rent()
        
        self.pests = list(Pest.objects.filter(is_alive=True))
        
        return self.get_state()
    
    def _update_weather(self):
        if self.weather:
            self.weather.temperature += random.uniform(-1.5, 1.5)
            self.weather.temperature = max(-5, min(45, self.weather.temperature))
            
            if random.random() < 0.08:
                self.weather.is_raining = not self.weather.is_raining
            
            self.weather.humidity += random.uniform(-8, 8)
            if self.weather.is_raining:
                self.weather.humidity = min(98, self.weather.humidity + 20)
            self.weather.humidity = max(10, min(98, self.weather.humidity))
            
            self.weather.step = self.step_count
            self.weather.save()
    
    def _reproduce_pests(self):
        for pest in self.pests:
            if pest.is_alive and pest.count > 0:
                temp_ok = self.weather.temperature >= pest.min_temp and self.weather.temperature <= pest.max_temp
                humid_ok = self.weather.humidity >= pest.min_humidity and self.weather.humidity <= pest.max_humidity
                
                if temp_ok and humid_ok and random.random() < 0.5:
                    old_count = pest.count
                    pest.reproduce()
                    if pest.count > old_count:
                        ActionLog.objects.create(
                            action_type='reproduce',
                            description=f"{pest.get_pest_type_display()} размножилисьБыло {old_count}, стало {pest.count}"
                        )
                    pest.save()
    
    def _damage_resources(self):
        for pest in self.pests:
            if not pest.is_alive or pest.count <= 0:
                continue
            
            affected_types = pest.affected_resources
            if not affected_types:
                continue
            
            suitable_resources = []
            for resource in self.resources:
                if resource.resource_type in affected_types and resource.quantity > 0:
                    dist = math.hypot(resource.x - pest.x, resource.y - pest.y)
                    suitable_resources.append((resource, dist))
            
            if not suitable_resources:
                continue
            
            suitable_resources.sort(key=lambda x: x[1])
            
            damage_radius = 30.0
            nearby_resources = []
            for resource, dist in suitable_resources:
                if dist <= damage_radius:
                    nearby_resources.append((resource, dist))
                else:
                    break
            
            if not nearby_resources:
                continue
            
            max_to_damage = min(3, len(nearby_resources))
            for i in range(max_to_damage):
                resource, dist = nearby_resources[i]
                
                distance_factor = max(0.3, 1.0 - (dist / damage_radius))
                damage = pest.damage_rate * pest.count * 0.09 * distance_factor
                
                resource.take_damage(damage)
                resource.quantity = max(0, resource.quantity - damage * 0.4)
                resource.save()
                
                if damage > 0.2 and random.random() < 0.08:
                    ActionLog.objects.create(
                        action_type='damage',
                        description=f"{pest.get_pest_type_display()} повредил {resource.get_resource_type_display()} (-{damage:.1f} ед.)"
                    )
    
    def _check_new_pests(self):
        if self.pest_spawn_counter < random.randint(1, 2):
            return
        
        self.pest_spawn_counter = 0
        
        pest_conditions = [
            {
                'type': 'rat',
                'temp': (0, 40),
                'humid': (20, 95),
                'food_types': ['food', 'soap', 'textile'],
                'affected': ['food', 'soap', 'textile'],
                'damage_rate': 0.3,
                'name': 'Крыса'
            },
            {
                'type': 'cockroach',
                'temp': (5, 42),
                'humid': (25, 98),
                'food_types': ['food', 'paper'],
                'affected': ['food', 'paper'],
                'damage_rate': 0.2,
                'name': 'Таракан'
            },
            {
                'type': 'moth',
                'temp': (5, 38),
                'humid': (20, 85),
                'food_types': ['textile'],
                'affected': ['textile'],
                'damage_rate': 0.25,
                'name': 'Моль'
            },
            {
                'type': 'woodworm',
                'temp': (3, 35),
                'humid': (25, 90),
                'food_types': ['building', 'furniture'],
                'affected': ['building', 'furniture'],
                'damage_rate': 0.35,
                'name': 'Древоточец'
            },
            {
                'type': 'mold',
                'temp': (0, 42),
                'humid': (40, 100),
                'food_types': ['food', 'paper', 'textile'],
                'affected': ['food', 'paper', 'textile'],
                'damage_rate': 0.15,
                'name': 'Плесень'
            },
            {
                'type': 'termite',
                'temp': (10, 38),
                'humid': (30, 95),
                'food_types': ['building', 'furniture'],
                'affected': ['building', 'furniture'],
                'damage_rate': 0.4,
                'name': 'Термит'
            },
            {
                'type': 'mouse',
                'temp': (-5, 38),
                'humid': (15, 95),
                'food_types': ['food', 'paper'],
                'affected': ['food', 'paper'],
                'damage_rate': 0.2,
                'name': 'Мышь'
            }
        ]
        
        random.shuffle(pest_conditions)
        selected_conditions = pest_conditions[:random.randint(2, 4)]
        
        for condition in selected_conditions:
            temp_ok = self.weather.temperature >= condition['temp'][0] and self.weather.temperature <= condition['temp'][1]
            humid_ok = self.weather.humidity >= condition['humid'][0] and self.weather.humidity <= condition['humid'][1]
            
            if temp_ok and humid_ok:
                has_food = False
                for resource in self.resources:
                    if resource.resource_type in condition['food_types'] and resource.quantity > 0:
                        has_food = True
                        break
                
                if has_food:
                    if random.random() < 0.70:
                        existing = Pest.objects.filter(pest_type=condition['type'], is_alive=True).first()
                        
                        if existing:
                            increase = random.randint(2, 6)
                            existing.count += increase
                            existing.damage_rate = condition['damage_rate']
                            existing.save()
                            ActionLog.objects.create(
                                action_type='new_pest',
                                description=f"{condition['name']} размножились! +{increase} особей"
                            )
                        else:
                            pest = Pest.objects.create(
                                name=f"{condition['type']}_{self.step_count}",
                                pest_type=condition['type'],
                                count=random.randint(3, 9),
                                x=random.uniform(5, 95),
                                y=random.uniform(5, 95),
                                affected_resources=condition['affected'],
                                min_temp=condition['temp'][0],
                                max_temp=condition['temp'][1],
                                min_humidity=condition['humid'][0],
                                max_humidity=condition['humid'][1],
                                is_alive=True,
                                health=100,
                                damage_rate=condition['damage_rate'],
                                reproduction_rate=random.uniform(0.03, 0.1)
                            )
                            
                            ActionLog.objects.create(
                                action_type='new_pest',
                                description=f"Появились {condition['name']} на складе! ({pest.count} особей)"
                            )
    
    def _collect_rent(self):
        if self.user:
            total_resources = sum(r.quantity for r in self.resources)
            rent = int(total_resources * 0.1) + 60
            self.user.money += rent
            self.user.rental_income += rent
            self.user.save()
    
    def use_poison(self, poison_id, x, y):
        try:
            poison = Poison.objects.get(id=poison_id)
            
            if self.user.money < poison.price:
                return {'success': False, 'message': 'Недостаточно средств!'}
            
            self.user.money -= poison.price
            self.user.save()
            
            killed = 0
            affected_pests = []
            skipped_pests = []
            
            effective_against = poison.effective_against if poison.effective_against else []
            
            for pest in self.pests:
                if not pest.is_alive:
                    continue
                
                dist = math.hypot(pest.x - x, pest.y - y)
                if dist <= poison.range_radius:
                    if len(effective_against) == 0:
                        pest.is_alive = False
                        pest.count = 0
                        pest.health = 0
                        pest.save()
                        killed += 1
                        affected_pests.append(pest)
                    else:
                        if pest.pest_type in effective_against:
                            pest.is_alive = False
                            pest.count = 0
                            pest.health = 0
                            pest.save()
                            killed += 1
                            affected_pests.append(pest)
                        else:
                            skipped_pests.append(pest.get_pest_type_display())
            
            if killed > 0:
                pest_names = ', '.join([p.get_pest_type_display() for p in affected_pests[:3]])
                if len(affected_pests) > 3:
                    pest_names += f' и еще {len(affected_pests)-3}'
                
                ActionLog.objects.create(
                    action_type='use_poison',
                    description=f"Использован {poison.name}, уничтожено {killed} вредителей ({pest_names})"
                )
                
                if skipped_pests:
                    unique_skipped = list(set(skipped_pests))
                    ActionLog.objects.create(
                        action_type='use_poison',
                        description=f"{poison.name} НЕ подействовал на: {', '.join(unique_skipped)}"
                    )
                
                self.pests = list(Pest.objects.filter(is_alive=True))
                return {'success': True, 'killed': killed, 'message': f'Уничтожено {killed} вредителей!'}
            
            else:
                pests_in_range = 0
                for pest in self.pests:
                    if pest.is_alive:
                        dist = math.hypot(pest.x - x, pest.y - y)
                        if dist <= poison.range_radius:
                            pests_in_range += 1
                
                if pests_in_range > 0:
                    effective_against_str = ', '.join(effective_against) if effective_against else 'всех'
                    ActionLog.objects.create(
                        action_type='use_poison',
                        description=f"Использован {poison.name}, но он не эффективен против вредителей в зоне (работает против: {effective_against_str})"
                    )
                    return {'success': True, 'killed': 0, 'message': f'{poison.name} не эффективен против вредителей в этой зоне (Работает против: {effective_against_str})'}
                else:
                    ActionLog.objects.create(
                        action_type='use_poison',
                        description=f"Использован {poison.name}, но в зоне действия не было вредителей"
                    )
                    return {'success': True, 'killed': 0, 'message': 'В зоне действия нет вредителей'}
            
        except Poison.DoesNotExist:
            return {'success': False, 'message': 'Средство не найдено'}
    
    def get_state(self):
        resources_data = []
        for r in self.resources:
            resources_data.append({
                'id': r.id,
                'name': r.name,
                'resource_type': r.resource_type,
                'type_label': r.get_resource_type_display(),
                'quantity': r.quantity,
                'max_quantity': r.max_quantity,
                'x': r.x,
                'y': r.y,
                'width': r.width,
                'height': r.height,
                'is_damaged': r.is_damaged,
                'damage_level': r.damage_level,
            })
        
        pests_data = []
        for p in self.pests:
            if p.is_alive:
                pests_data.append({
                    'id': p.id,
                    'name': p.name,
                    'pest_type': p.pest_type,
                    'type_label': p.get_pest_type_display(),
                    'count': p.count,
                    'x': p.x,
                    'y': p.y,
                    'health': p.health,
                })
        
        poisons_data = []
        for p in self.poisons:
            poisons_data.append({
                'id': p.id,
                'name': p.name,
                'poison_type': p.poison_type,
                'price': p.price,
                'power': p.power,
                'range_radius': p.range_radius,
                'quantity': p.quantity,
                'effective_against': p.effective_against,
            })
        
        logs = ActionLog.objects.order_by('-created_at')[:30]
        logs_data = [{'description': l.description, 'created_at': l.created_at.strftime('%H:%M:%S')} for l in logs]
        
        return {
            'step': self.step_count,
            'user': {
                'money': self.user.money if self.user else 0,
                'rental_income': self.user.rental_income if self.user else 0,
            },
            'weather': {
                'temperature': self.weather.temperature if self.weather else 22,
                'humidity': self.weather.humidity if self.weather else 50,
                'is_raining': self.weather.is_raining if self.weather else False,
            },
            'resources': resources_data,
            'pests': pests_data,
            'poisons': poisons_data,
            'logs': logs_data,
            'total_pests': len(pests_data),
            'total_resources': sum(r.quantity for r in self.resources),
        }