import math
import random
from collections import defaultdict
from .models import Plant, PlantSpecies, Environment, SoilGrid

class PlantSimulator:
    def __init__(self, environment_id):
        self.environment = Environment.objects.get(id=environment_id)
        self.width = self.environment.width
        self.height = self.environment.height
        self.plants = list(Plant.objects.filter(alive=True))
        self.soil = self._load_soil()
        self.step_count = 0
        
        self._load_rain_state()
        self.rain_has_occurred = self.environment.rain_has_occurred
    
    def _load_rain_state(self):
        self.rain_active = self.environment.rain_active
        self.rain_x = self.environment.rain_x
        self.rain_y = self.environment.rain_y
        self.rain_radius = self.environment.rain_radius
        self.rain_direction_x = self.environment.rain_direction_x
        self.rain_direction_y = self.environment.rain_direction_y
        self.rain_intensity = self.environment.rain_intensity
        self.rain_duration = self.environment.rain_duration
        self.rain_max_duration = self.environment.rain_max_duration
    
    def _save_rain_state(self):
        self.environment.rain_active = self.rain_active
        self.environment.rain_x = self.rain_x
        self.environment.rain_y = self.rain_y
        self.environment.rain_radius = self.rain_radius
        self.environment.rain_direction_x = self.rain_direction_x
        self.environment.rain_direction_y = self.rain_direction_y
        self.environment.rain_intensity = self.rain_intensity
        self.environment.rain_duration = self.rain_duration
        self.environment.rain_max_duration = self.rain_max_duration
        self.environment.rain_has_occurred = self.rain_has_occurred
        self.environment.save()
    
    def _start_rain(self):
        self.rain_x = random.uniform(15, self.width - 15)
        self.rain_y = random.uniform(15, self.height - 15)
        self.rain_radius = random.uniform(20, 35)
        
        angle = random.uniform(0, 2 * math.pi)
        self.rain_direction_x = math.cos(angle)
        self.rain_direction_y = math.sin(angle)
        
        self.rain_intensity = random.uniform(5, 10)
        self.rain_max_duration = random.randint(8, 15)
        self.rain_duration = 0
        self.rain_active = True
        self.rain_has_occurred = True
        
        # КОММЕНТАРИЙ УБРАН
        # print("=" * 60)
        # print(f"🌧️ДОЖДЬ НАЧАЛСЯ")
        # print(f"   Позиция: ({self.rain_x:.1f}, {self.rain_y:.1f})")
        # print(f"   Радиус: {self.rain_radius:.1f}")
        # print(f"   Интенсивность: {self.rain_intensity:.1f}")
        # print(f"   Длительность: {self.rain_max_duration} шагов")
        # print("=" * 60)
        self._save_rain_state()
    
    def _update_rain(self):
        if not self.rain_active:
            return
        
        self.rain_duration += 1
        
        self.rain_x += self.rain_direction_x * 0.6
        self.rain_y += self.rain_direction_y * 0.6
        
        if self.rain_x < -15 or self.rain_x > self.width + 15 or self.rain_y < -15 or self.rain_y > self.height + 15:
            self.rain_active = False
            # print("🌤️ ДОЖДЬ ЗАКОНЧИЛСЯ")
            self._save_rain_state()
            return
        
        if self.rain_duration >= self.rain_max_duration:
            self.rain_active = False
            # print(f"🌤️ ДОЖДЬ ЗАКОНЧИЛСЯ (длился {self.rain_duration} шагов)")
            self._save_rain_state()
            return
        
        self._apply_rain_water()
        self._save_rain_state()
    
    def _apply_rain_water(self):
        rain_radius_sq = self.rain_radius * self.rain_radius
        watered_cells = 0
        
        for (x, y), resources in self.soil.items():
            dx = x - self.rain_x
            dy = y - self.rain_y
            dist_sq = dx * dx + dy * dy
            
            if dist_sq <= rain_radius_sq:
                dist_factor = 1 - (math.sqrt(dist_sq) / self.rain_radius)
                water_add = self.rain_intensity * dist_factor * 1.2
                
                self.soil[(x, y)]['water'] += water_add
                watered_cells += 1
                
                if self.soil[(x, y)]['water'] > 100.0:
                    self.soil[(x, y)]['water'] = 100.0
        
        # if watered_cells > 0 and self.step_count % 3 == 0:
        #     print(f"  💧 Добавлено влаги в {watered_cells} ячеек")
    
    def _is_plant_in_rain(self, plant):
        if not self.rain_active:
            return False
        dist = math.hypot(plant.x - self.rain_x, plant.y - self.rain_y)
        return dist <= self.rain_radius
    
    def _load_soil(self):
        grid = {}
        for cell in SoilGrid.objects.filter(environment=self.environment):
            grid[(cell.x, cell.y)] = {'water': cell.water, 'nutrients': cell.nutrients}
        return grid
    
    def _get_soil(self, x, y):
        key = (int(x), int(y))
        if key in self.soil:
            return self.soil[key]
        return {'water': 100.0, 'nutrients': 100.0}
    
    def _set_soil(self, x, y, water, nutrients):
        key = (int(x), int(y))
        if key in self.soil:
            self.soil[key]['water'] = max(0, water)
            self.soil[key]['nutrients'] = max(0, nutrients)
    
    def _diffuse_soil(self):
        new_grid = {}
        for key, val in self.soil.items():
            new_grid[key] = val.copy()
        for (x, y), resources in self.soil.items():
            neighbors = []
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if (nx, ny) in self.soil:
                        neighbors.append(self.soil[(nx, ny)])
            if neighbors:
                avg_water = sum(n['water'] for n in neighbors) / len(neighbors)
                avg_nutrients = sum(n['nutrients'] for n in neighbors) / len(neighbors)
                diff = self.environment.diffusion_rate
                new_grid[(x, y)]['water'] += (avg_water - resources['water']) * diff
                new_grid[(x, y)]['nutrients'] += (avg_nutrients - resources['nutrients']) * diff
                new_grid[(x, y)]['water'] += self.environment.water_replenishment * 0.1
                new_grid[(x, y)]['nutrients'] += self.environment.nutrient_replenishment * 0.1
        self.soil = new_grid
    
    def _compute_resources(self):
        resources = defaultdict(lambda: {'water': 0.0, 'nutrients': 0.0})
        
        shade_factors = {}
        for plant in self.plants:
            if plant.alive:
                shade_factors[plant.id] = plant.get_shade_factor(self.plants)
        
        for (x, y), soil in self.soil.items():
            covering = []
            for plant in self.plants:
                if not plant.alive:
                    continue
                dist = math.hypot(x - plant.x, y - plant.y)
                if dist <= plant.radius:
                    covering.append(plant)
            
            if covering:
                covering_sorted = sorted(covering, key=lambda p: p.height, reverse=True)
                
                total_score = 0
                scores = {}
                
                for i, plant in enumerate(covering_sorted):
                    height_bonus = 1.0 + (i / max(1, len(covering_sorted))) * 3.0
                    shade_penalty = 1.0 - shade_factors.get(plant.id, 0) * 0.6
                    score = plant.species.aggressiveness * height_bonus * shade_penalty
                    scores[plant.id] = score
                    total_score += score
                
                if total_score > 0:
                    for plant in covering_sorted:
                        share = scores[plant.id] / total_score
                        resources[plant.id]['water'] += soil['water'] * share * 0.03
                        resources[plant.id]['nutrients'] += soil['nutrients'] * share * 0.03
                        
                        consumed_water = soil['water'] * share * 0.03
                        consumed_nutrients = soil['nutrients'] * share * 0.03
                        self._set_soil(x, y, 
                                      soil['water'] - consumed_water, 
                                      soil['nutrients'] - consumed_nutrients)
        
        return resources
    
    def step(self):
        self.step_count += 1
        
        if not self.rain_active and not self.rain_has_occurred and random.random() < 0.15:
            self._start_rain()
        
        if self.rain_active:
            self._update_rain()
        
        if not self.rain_active:
            for plant in self.plants:
                if plant.alive and plant.current_light < 1.0:
                    plant.current_light = min(1.0, plant.current_light + 0.08)
        
        self._diffuse_soil()
        plant_resources = self._compute_resources()
        
        dying_plants = []
        
        for plant in self.plants:
            if not plant.alive:
                continue
            
            res = plant_resources.get(plant.id, {'water': 100.0, 'nutrients': 100.0})
            
            if self.rain_active:
                in_rain = self._is_plant_in_rain(plant)
                if in_rain:
                    water_increase = random.uniform(5.0, 10.0) * (self.rain_intensity / 5)
                    new_water = min(100.0, plant.current_water + water_increase)
                    plant.current_water = new_water
                    
                    rain_light_reduction = 0.3 + (self.rain_intensity / 20)
                    plant.current_light = max(0.1, plant.current_light * (1 - rain_light_reduction))
            
            plant.update(
                res['water'], 
                res['nutrients'], 
                self.plants, 
                self.environment.global_light
            )
            
            if plant.is_dying:
                dying_plants.append(plant)
            
            plant.save()
        
        self.plants = [p for p in self.plants if p.alive]
        self._save_soil()
        
        self.environment.step += 1
        self.environment.save()
        
        alive_count = len([p for p in self.plants if p.alive])
        
                
        return {
            'step': self.environment.step,
            'plants_count': len(self.plants),
            'alive': alive_count,
            'dying': len(dying_plants),
            'rain_active': self.rain_active,
            'rain_x': self.rain_x,
            'rain_y': self.rain_y,
            'rain_radius': self.rain_radius,
            'rain_intensity': self.rain_intensity,
            'rain_duration': self.rain_duration,
            'rain_max_duration': self.rain_max_duration,
            'rain_direction_x': self.rain_direction_x,
            'rain_direction_y': self.rain_direction_y,
            'rain_has_occurred': self.rain_has_occurred
        }
    
    def _save_soil(self):
        for (x, y), resources in self.soil.items():
            SoilGrid.objects.update_or_create(
                environment=self.environment,
                x=x,
                y=y,
                defaults={
                    'water': resources['water'],
                    'nutrients': resources['nutrients']
                }
            )
    
    def get_state(self):
        plants_data = []
        for plant in self.plants:
            if plant.alive:
                plants_data.append({
                    'id': plant.id, 'x': plant.x, 'y': plant.y,
                    'radius': plant.radius, 'height': plant.height,
                    'color': plant.species.color, 
                    'species': plant.species.name,
                    'plant_type': plant.species.plant_type,
                    'letter': plant.species.letter,
                    'shade_tolerant': plant.species.shade_tolerant,
                    'alive': plant.alive, 
                    'energy': plant.energy, 
                    'age': plant.age,
                    'current_water': plant.current_water,
                    'current_nutrients': plant.current_nutrients,
                    'current_light': plant.current_light,
                    'hunger_days': plant.hunger_days,
                    'is_dying': plant.is_dying
                })
        
        soil_data = []
        for (x, y), resources in list(self.soil.items())[:500]:
            soil_data.append({'x': x, 'y': y, 'water': resources['water'], 'nutrients': resources['nutrients']})
        
        return {
            'step': self.environment.step,
            'plants': plants_data,
            'soil': soil_data,
            'width': self.width,
            'height': self.height,
            'global_light': self.environment.global_light,
            'rain_active': self.rain_active,
            'rain_x': self.rain_x,
            'rain_y': self.rain_y,
            'rain_radius': self.rain_radius,
            'rain_intensity': self.rain_intensity,
            'rain_duration': self.rain_duration,
            'rain_max_duration': self.rain_max_duration,
            'rain_direction_x': self.rain_direction_x,
            'rain_direction_y': self.rain_direction_y,
            'rain_has_occurred': self.rain_has_occurred
        }