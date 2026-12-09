// Gun smoke rising from behind the weapon. Runs before the weapon is drawn, so the gun covers the base of the plume and
// the smoke appears to come up from under it. Density is noise carried upward with a slow sideways sway; the plume
// widens and thins as it rises, and its height follows the amount.

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float vnoise(vec2 p)
{
	vec2 i = floor(p), f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}

float fbm(vec2 p)
{
	float v = 0.0, a = 0.5;
	for (int k = 0; k < 4; k++) { v += a * vnoise(p); p = p * 2.03 + vec2(1.7, 9.2); a *= 0.5; }
	return v;
}

void main()
{
	vec4 scene = texture(InputTexture, TexCoord);
	if (uAmount <= 0.0) { FragColor = scene; return; }
	vec2 res = vec2(textureSize(InputTexture, 0));
	float aspect = res.x / res.y;
	vec2 d = (TexCoord - uSource) * vec2(aspect, 1.0);      // offset from the source, in screen heights
	float w = max(uThickness, 1e-4);                         // plume width at the source, share of screen height
	float t = InputTime;

	float len = w * (3.0 + 9.0 * clamp(uAmount, 0.0, 1.5)); // plume height follows the amount
	float up = d.y / len;                                    // 0 at the source, 1 at the top
	float sway = 0.35 * w * sin(d.y / w * 0.9 - t * 1.3) * clamp(up * 2.0, 0.0, 1.0);
	float halfw = w * (0.5 + 1.6 * clamp(up, 0.0, 1.0));     // widens as it rises
	float side = (d.x - sway) / halfw;

	vec2 p = vec2(d.x / w, d.y / w - t * 1.6) * 0.9;         // carried upward
	float n = fbm(p + vec2(0.0, fbm(p * 0.7 + t * 0.15) * 1.5));
	float env = exp(-2.5 * side * side)
	          * smoothstep(-0.05, 0.05, up)                  // starts at the source
	          * (1.0 - smoothstep(0.55, 1.0, up))            // thins out to nothing at the top
	          / (1.0 + 0.8 * clamp(up, 0.0, 1.0));           // spreads out, so less dense higher up
	float density = smoothstep(0.22, 0.62, n) * env;
	float alpha = clamp(density * uDensity * min(uAmount, 1.0), 0.0, 0.9);

	vec3 smoke = uTint * uLight;
	FragColor = vec4(mix(scene.rgb, smoke, alpha), scene.a);
}
