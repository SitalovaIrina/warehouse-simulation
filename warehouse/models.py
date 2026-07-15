import random
from django.db import models

class Resource(models.Model):
    RESOURCE_TYPES = [
        ('food', 'Продукты'),
        ('building', 'Стройматериалы'),
        ('furniture', 'Мебель'),
        ('textile', 'Текстиль'),
        ('metal', 'Металл'),
        ('paper', 'Бумага'),
        ('soap', 'Мыло'),
        ('chemical', 'Химикаты'),
        ('electronics', 'Электроника'),
    ]
    
    name = models.CharField(max_length=100)
    resource_type = models.CharField(max_length=20, choices=RESOURCE_TYPES)
    quantity = models.FloatField(default=100)
    max_quantity = models.FloatField(default=100)
    x = models.FloatField(default=0)
    y = models.FloatField(default=0)
    width = models.FloatField(default=20)
    height = models.FloatField(default=20)
    
    is_damaged = models.BooleanField(default=False)
    damage_level = models.FloatField(default=0.0)
    
    def __str__(self):
        return f"{self.get_resource_type_display()} - {self.quantity} ед."
    
    def take_damage(self, amount):
        self.damage_level = min(100, self.damage_level + amount)
        if self.damage_level > 70:
            self.is_damaged = True
        self.save()
    
    def repair(self, amount):
        self.damage_level = max(0, self.damage_level - amount)
        if self.damage_level <= 50:
            self.is_damaged = False
        self.save()

class Pest(models.Model):
    PEST_TYPES = [
        ('rat', 'Крыса'),
        ('mouse', 'Мышь'),
        ('cockroach', 'Таракан'),
        ('moth', 'Моль'),
        ('woodworm', 'Древоточец'),
        ('fungus', 'Грибок'),
        ('mold', 'Плесень'),
        ('ant', 'Муравей'),
        ('termite', 'Термит'),
    ]
    
    name = models.CharField(max_length=100)
    pest_type = models.CharField(max_length=20, choices=PEST_TYPES)
    count = models.IntegerField(default=1)
    x = models.FloatField(default=0)
    y = models.FloatField(default=0)
    
    health = models.FloatField(default=100)
    reproduction_rate = models.FloatField(default=0.1)
    damage_rate = models.FloatField(default=0.5)
    resistance = models.FloatField(default=1.0)
    
    min_temp = models.FloatField(default=15)
    max_temp = models.FloatField(default=30)
    min_humidity = models.FloatField(default=40)
    max_humidity = models.FloatField(default=80)
    
    affected_resources = models.JSONField(default=list)
    is_alive = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.get_pest_type_display()} (кол-во: {self.count})"
    
    def reproduce(self):
        if self.count < 100 and self.is_alive:
            self.count += int(self.reproduction_rate * self.count)
            self.count = min(self.count, 100)
            self.save()
    
    def take_damage_from_poison(self, poison_power):
        damage = poison_power / self.resistance
        self.health -= damage
        if self.health <= 0:
            self.is_alive = False
            self.count = 0
        self.save()

class Poison(models.Model):
    POISON_TYPES = [
        ('chemical', 'Химическое'),
        ('biological', 'Биологическое'),
        ('physical', 'Физическое'),
        ('natural', 'Натуральное'),
    ]
    
    name = models.CharField(max_length=100)
    poison_type = models.CharField(max_length=20, choices=POISON_TYPES)
    price = models.IntegerField(default=100)
    power = models.FloatField(default=10)
    range_radius = models.FloatField(default=20)
    quantity = models.IntegerField(default=5)
    
    effective_against = models.JSONField(default=list)
    
    def __str__(self):
        return f"{self.name} ({self.price} руб.)"

class User(models.Model):
    name = models.CharField(max_length=100)
    money = models.IntegerField(default=1000)
    rental_income = models.IntegerField(default=0)
    
    def __str__(self):
        return f"{self.name} - {self.money} руб."

class ActionLog(models.Model):
    action_type = models.CharField(max_length=50)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.action_type} - {self.created_at}"

class Weather(models.Model):
    temperature = models.FloatField(default=22)
    humidity = models.FloatField(default=50)
    is_raining = models.BooleanField(default=False)
    step = models.IntegerField(default=0)
    
    def __str__(self):
        return f"{self.temperature}°C, {self.humidity}% влажности"