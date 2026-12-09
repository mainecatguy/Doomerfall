// Test-only driver for the DDOffgas shader: strength, radius and muzzle point come from cvars every tic.
class DDOffgasTest : StaticEventHandler
{
	override void UiTick()
	{
		CVar s = CVar.FindCVar("dd_offgas_strength");
		if (!s) return;
		double strength = s.GetFloat();
		PPShader.SetEnabled("DDOffgas", strength > 0);
		PPShader.SetUniform1f("DDOffgas", "uStrength", strength);
		PPShader.SetUniform1f("DDOffgas", "uRadius", CVar.FindCVar("dd_offgas_radius").GetFloat());
		PPShader.SetUniform2f("DDOffgas", "uMuzzle", (CVar.FindCVar("dd_offgas_x").GetFloat(), CVar.FindCVar("dd_offgas_y").GetFloat()));
	}

}

class DDSmokeTest : StaticEventHandler
{
	override void UiTick()
	{
		CVar a = CVar.FindCVar("dd_smoke_amount");
		if (!a) return;
		double amount = a.GetFloat();
		// Test shots: a puff every dd_smoke_puff_period seconds, timed from the level clock.
		double puff = CVar.FindCVar("dd_smoke_puff").GetFloat();
		double period = max(CVar.FindCVar("dd_smoke_puff_period").GetFloat(), 0.1);
		double age = level ? (level.maptime / 35.0) % period : -1;
		PPShader.SetEnabled("DDSmoke", amount > 0 || puff > 0);
		PPShader.SetUniform1f("DDSmoke", "uPuff", puff);
		PPShader.SetUniform1f("DDSmoke", "uPuffAge", age);
		PPShader.SetUniform1f("DDSmoke", "uPuffAdd", CVar.FindCVar("dd_smoke_puff_add").GetFloat());
		PPShader.SetUniform1f("DDSmoke", "uAmount", amount);
		PPShader.SetUniform1f("DDSmoke", "uThickness", CVar.FindCVar("dd_smoke_thickness").GetFloat());
		PPShader.SetUniform1f("DDSmoke", "uLight", CVar.FindCVar("dd_smoke_light").GetFloat());
		PPShader.SetUniform1f("DDSmoke", "uDensity", CVar.FindCVar("dd_smoke_density").GetFloat());
		PPShader.SetUniform1f("DDSmoke", "uSheen", CVar.FindCVar("dd_smoke_sheen").GetFloat());
		PPShader.SetUniform3f("DDSmoke", "uTint", (CVar.FindCVar("dd_smoke_r").GetFloat(), CVar.FindCVar("dd_smoke_g").GetFloat(), CVar.FindCVar("dd_smoke_b").GetFloat()));
		PPShader.SetUniform2f("DDSmoke", "uSource", (CVar.FindCVar("dd_offgas_x").GetFloat(), CVar.FindCVar("dd_offgas_y").GetFloat()));
	}
}
