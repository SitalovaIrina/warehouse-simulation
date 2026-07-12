import math
import random
from django.db import models

def circle_intersection_area(r1, r2, d):
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return math.pi * min(r1, r2) ** 2
    r1_sq = r1 * r1
    r2_sq = r2 * r2
    d_sq = d * d
    part1 = r1_sq * math.acos((d_sq + r1_sq - r2_sq) / (2 * d * r1))
    part2 = r2_sq * math.acos((d_sq + r2_sq - r1_sq) / (2 * d * r2))
    part3 = 0.5 * math.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2))
    return part1 + part2 - part3

class PlantSpecies(models.Model):
    TYPE_CHOICES = [
        ('tree', 'Дерево'),
        ('shrub', 'Кустарник'),
        ('grass', 'Трава'),
    ]
    
    name = models.CharField(max_length=100)
    plant_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='tree')
    color = models.CharField(max_length=7, default="#2e8b57")
    letter = models.CharField(max_length=1, default='Д')
    
    growth_rate = models.FloatField(default=0.5)
    max_radius = models.FloatField(default=15.0)
    max_height = models.FloatField(default=8.0)
    
    light_opt = models.FloatField(default=0.6)
    light_tolerance = models.FloatField(default=0.3)
    shade_tolerant = models.BooleanField(default=False)
    
    aggressiveness = models.FloatField(default=1.0)
    k_water = models.FloatField(default=3.0)
    k_nutrients = models.FloatField(default=3.0)
    
    seed_probability = models.FloatField(default=0.05)
    seed_radius = models.FloatField(default=8.0)
    
    def __str__(self):
        return f"{self.name} ({self.get_plant_type_display()})"

class Plant(models.Model):
    species = models.ForeignKey(PlantSpecies, on_delete=models.CASCADE)
    x = models.FloatField()
    y = models.FloatField()
    radius = models.FloatField(default=0.8)
    height = models.FloatField(default=0.2)
    alive = models.BooleanField(default=True)
    energy = models.FloatField(default=50.0)
    age = models.IntegerField(default=0)
    
    current_water = models.FloatField(default=100.0)
    current_nutrients = models.FloatField(default=100.0)
    current_light = models.FloatField(default=1.0)
    
    hunger_days = models.IntegerField(default=0)
    is_dying = models.BooleanField(default=False)
    
    def get_shade_factor(self, plants):
        if self.radius <= 0 or not self.alive:
            return 0.0
        total_shade = 0.0
        my_area = math.pi * self.radius * self.radius
        for other in plants:
            if other.id == self.id or not other.alive or other.height <= self.height:
                continue
            dist = math.hypot(self.x - other.x, self.y - other.y)
            if dist < other.radius + self.radius:
                intersection = circle_intersection_area(self.radius, other.radius, dist)
                total_shade += intersection / my_area
        return min(total_shade, 0.9)
    
    def get_light_factor(self, plants, global_light=0.8):
        shade = self.get_shade_factor(plants)
        actual_light = global_light * (1 - shade)
        
        rain_factor = self.current_light / 1.0 if self.current_light > 0 else 1.0
        
        self.current_light = actual_light * rain_factor
        
        if self.species.shade_tolerant:
            opt = self.species.light_opt * 0.5
            diff = actual_light - opt
        else:
            diff = actual_light - self.species.light_opt
        
        sigma = self.species.light_tolerance
        factor = math.exp(-(diff * diff) / (2 * sigma * sigma))
        return factor
    
    def calculate_growth(self, water, nutrients):
        species = self.species
        f_water = water / (water + species.k_water) if water > 0 else 0
        f_nutrients = nutrients / (nutrients + species.k_nutrients) if nutrients > 0 else 0
        base_growth = species.growth_rate * f_water * f_nutrients
        size_ratio = 1 - (self.radius / species.max_radius)
        growth = base_growth * max(0.1, size_ratio)
        growth *= species.aggressiveness
        return growth
    
    def update(self, water, nutrients, all_plants, global_light=0.8):
        if not self.alive:
            return False
        
        self.age += 1
        species = self.species
        
        light_factor = self.get_light_factor(all_plants, global_light)
        
        growth = self.calculate_growth(water, nutrients)
        growth *= light_factor
        
        water_bonus = 1.0
        if water > 15:
            water_bonus = 1.0 + min(1.5, (water - 15) / 25)
        growth *= water_bonus
        
        if self.species.shade_tolerant and self.current_water > 50:
            rain_bonus = 1.0 + (self.current_water - 50) / 15
            growth *= rain_bonus
        
        resource_consumption = growth * 0.6
        self.current_water = max(0, self.current_water - resource_consumption * 3.0)
        self.current_nutrients = max(0, self.current_nutrients - resource_consumption * 3.0)
        
        evaporation = 0.3
        if self.current_water > 0:
            self.current_water = max(0, self.current_water - evaporation)
        if self.current_light > 0.7:
            self.current_water = max(0, self.current_water - 0.05)
        
        if not self.is_dying:
            self.radius += growth * 0.25
            self.radius = min(self.radius, species.max_radius)
            self.radius = max(self.radius, 0.1)
            
            height_growth = growth * 0.1
            self.height += height_growth
            self.height = min(self.height, species.max_height)
        
        if self.current_water < 15 or self.current_nutrients < 15:
            self.hunger_days += 1
        else:
            if self.hunger_days > 0:
                self.hunger_days -= 1
            if self.is_dying and self.current_water > 30 and self.current_nutrients > 30:
                self.is_dying = False
                print(f"  🌱 Растение {self.id}({species.letter}) ВОССТАНОВИЛОСЬ!")

        if self.hunger_days > 10 and self.current_water < 10 and self.current_nutrients < 10:
            self.is_dying = True
        
        if self.is_dying:
            self.radius *= 0.97
            self.radius = max(self.radius, 0.1)
            self.height *= 0.97
            self.height = max(self.height, 0.05)
        
        if self.radius < 0.05 or self.age > 3000:
            self.alive = False
            self.radius = 0
            self.height = 0
            print(f"  💀 Растение {self.id}({species.letter}) УМЕРЛО! (голод: {self.hunger_days} дней)")
            return False
        
        stress = 0
        stress += (1 - light_factor) * 0.4
        stress += (1 - self.current_water / (self.current_water + species.k_water)) * 0.3 if self.current_water > 0 else 0.3
        stress += (1 - self.current_nutrients / (self.current_nutrients + species.k_nutrients)) * 0.3 if self.current_nutrients > 0 else 0.3
        
        self.energy += growth * 8
        self.energy = min(self.energy, 200)
        
        return False

class Environment(models.Model):
    name = models.CharField(max_length=100, default="Лес")
    width = models.IntegerField(default=100)
    height = models.IntegerField(default=100)
    global_light = models.FloatField(default=0.8)
    water_replenishment = models.FloatField(default=0.5)
    nutrient_replenishment = models.FloatField(default=0.4)
    diffusion_rate = models.FloatField(default=0.1)
    step = models.IntegerField(default=0)
    is_running = models.BooleanField(default=False)
    
    rain_active = models.BooleanField(default=False)
    rain_x = models.FloatField(default=50.0)
    rain_y = models.FloatField(default=50.0)
    rain_radius = models.FloatField(default=30.0)
    rain_direction_x = models.FloatField(default=1.0)
    rain_direction_y = models.FloatField(default=0.0)
    rain_intensity = models.FloatField(default=5.0)
    rain_duration = models.IntegerField(default=0)
    rain_max_duration = models.IntegerField(default=10)
    
    rain_has_occurred = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.name} (шаг {self.step})"

class SoilGrid(models.Model):
    environment = models.ForeignKey(Environment, on_delete=models.CASCADE, related_name='soil_grids')
    x = models.IntegerField()
    y = models.IntegerField()
    water = models.FloatField(default=100.0)
    nutrients = models.FloatField(default=100.0)
    
    class Meta:
        unique_together = ('environment', 'x', 'y')
        indexes = [models.Index(fields=['environment', 'x', 'y'])]