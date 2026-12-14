// [Doomerfall] Alarm for changes made while UZDoom predicts the player (dd_predict_alarm.cpp).
#pragma once

class DObject;

// Marks UZDoom's own prediction (P_PredictClient): what it spawns or changes is the engine's, not an alarm.
struct DDPredictScope
{
	DDPredictScope();
	~DDPredictScope();
};

void DD_PredictAlarmSpawn(DObject *obj);	// an object created while predicting (NetworkEntityManager::AddPredictedEntity)
void DD_PredictAlarmForget(DObject *obj);	// it was destroyed before prediction ended
void DD_PredictAlarmVerify(DObject *obj);	// prediction ends and it is still there: it will be destroyed
void DD_PredictAlarmDestroy(DObject *obj);	// a networked object destroyed while predicting
void DD_PredictAlarmUnpredict();	// P_UnPredictClient, before the player is restored
