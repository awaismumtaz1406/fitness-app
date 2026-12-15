from django.test import SimpleTestCase,Client,override_settings
from django.core import mail
from django.utils import timezone
from mongoengine.connection import get_db
from apps.dashboard.metrics import category,calculate,levels
from apps.dashboard.models import Snapshot
from datetime import timedelta

class Platform(SimpleTestCase):
    def setUp(self):
        db=get_db()
        self.assertEqual(db.name,"fitness_test")
        for name in db.list_collection_names():
            db[name].delete_many({})
        self.credentials=dict(username="islamabad",email="member@example.com",password1="UniquePassword!36",password2="UniquePassword!36")
        self.assertEqual(self.client.post("/signup/",self.credentials).status_code,302)
        self.details=dict(age=30,gender="male",weight_kg=80,height_cm=180,activity="Moderate",goal_weight_kg=70,goal="maintain")

    def api(self,path,data=None,method="post",status=200):
        response=getattr(self.client,method)("/api/me/"+path+"/",data,content_type="application/json")
        self.assertEqual(response.status_code,status,response.content[:300])
        return response.json() if status!=204 else None

    def test_account(self):
        for changes in [dict(username="ISLAMABAD",email="a@example.com"),dict(username="other",email="MEMBER@example.com"),dict(email="abc"),dict(password1="123",password2="123"),dict(username="bad name")]:
            self.assertContains(Client().post("/signup/",dict(self.credentials,**changes)),"errorlist")
        stolen=self.client.cookies["sessionid"].value
        self.client.post("/logout/")
        self.client.cookies["sessionid"]=stolen
        self.assertEqual(self.client.get("/profile/").status_code,302)
        self.client.post("/forgot/",dict(email=self.credentials["email"]))
        link=mail.outbox[0].body.splitlines()[-1]
        self.assertEqual(self.client.post(link,dict(new_password1="Safer!New943",new_password2="Safer!New943")).status_code,302)
        self.assertEqual(self.client.get(link).status_code,404)
        for i in range(11):
            response=self.client.post("/login/",dict(username="wrong",password="wrong"))
        self.assertEqual(response.status_code,429)

    def test_profile(self):
        for activity,multiplier in levels.items():
            self.assertEqual(calculate(dict(self.details,activity=activity))["tdee"],round(1780*multiplier))
        self.assertEqual([category(x) for x in (18.49,18.5,25,30)],["Underweight","Normal","Overweight","Obese"])
        for bad in [dict(height_cm=0),dict(weight_kg=0),dict(age=17),dict(goal_weight_kg=-2)]:
            self.api("profile",dict(self.details,**bad),"patch",400)
        self.api("profile",self.details,"patch")
        p=self.api("profile",dict(full_name="Test",goal="cut"),"patch")
        self.assertEqual((p["calories"],p["macros"]["protein"]),(2483,186))
        self.assertEqual(Snapshot.objects.count(),1)
        row=self.api("measurements",dict(weight_kg=78),status=201)
        path="measurements/"+row["id"]
        self.api(path,dict(weight_kg=77),"patch")
        self.assertEqual(self.api("profile",method="get")["weight_kg"],77)
        self.api(path,method="delete",status=204)
        self.assertEqual(self.api("profile",method="get")["full_name"],"Test")

    def test_water(self):
        self.assertEqual(self.api("water",method="get")["amount_ml"],0)
        for path,total in [("increment",250),("increment",500),("decrement",250),("decrement",0),("decrement",0)]:
            self.assertEqual(self.api("water/"+path,{})["amount_ml"],total)
        self.assertEqual(self.api("water/increment",dict(amount_ml=3000))["percent"],120)
        from unittest.mock import patch
        tomorrow=timezone.localdate()+timedelta(days=1)
        with patch("apps.nutrition.services.timezone.localdate",return_value=tomorrow):
            self.assertEqual(self.api("water",method="get")["amount_ml"],0)
        self.assertEqual(self.api("water",method="get")["amount_ml"],3000)
        self.assertEqual(self.api("water/reset",{})["amount_ml"],0)
        self.api("water/increment",dict(amount_ml=-1),status=400)
