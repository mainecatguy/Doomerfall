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
	if (uAmount <= 0.0 && uPuff <= 0.0) { FragColor = scene; return; }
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
	vec2 warp = vec2(fbm(p * 0.6 + vec2(t * 0.12, 3.1)), fbm(p * 0.6 + vec2(7.4, -t * 0.1)));
	float n = fbm(p + (warp - 0.5) * 2.0);                   // curling, folded detail
	float env = exp(-2.5 * side * side)
	          * smoothstep(-0.05, 0.05, up)                  // starts at the source
	          * (1.0 - smoothstep(0.55, 1.0, up))            // thins out to nothing at the top
	          / (1.0 + 0.8 * clamp(up, 0.0, 1.0));           // spreads out, so less dense higher up
	// Noise only modulates a filled core (no hard threshold), so the plume has texture but no holes. Near the edges the
	// envelope is low, so the noise still breaks the outline up into wisps.
	float density = env * mix(0.45, 1.0, smoothstep(0.2, 0.75, n));
	float alpha = uAmount > 0.0 ? density * uDensity * min(uAmount, 1.0) : 0.0;
	float glow = 0.0;   // additive part of the puff

	// Shot puff: a brief burst at the muzzle on each shot. It swells outward and up and fades over uPuffTime seconds,
	// handing over to the plume. uPuffAge is the time since the shot (the game sets it); uPuff is its strength.
	if (uPuff > 0.0 && uPuffAge >= 0.0 && uPuffAge < uPuffTime)
	{
		float k = uPuffAge / uPuffTime;                       // 0 at the shot, 1 when gone
		vec2 c = vec2(0.0, w * (0.4 + 2.2 * sqrt(k)));         // rises, fast at first
		float pr = w * (0.7 + 2.6 * sqrt(k));                  // swells
		vec2 pd = (d - c) / pr;
		vec2 pp = d / w * 1.3 + vec2(0.0, -uPuffAge * 2.0) + 11.0;
		float pn = fbm(pp + (vec2(fbm(pp * 0.8), fbm(pp * 0.8 + 5.2)) - 0.5) * 1.6);
		float body = exp(-2.2 * dot(pd, pd)) * mix(0.35, 1.0, smoothstep(0.25, 0.75, pn));
		float fade = (1.0 - k) * (1.0 - k) * smoothstep(0.0, 0.06, k);
		// uPuffAdd 0: ordinary smoke that covers the scene. 1: additive, a faint light-catching burst (the flash and
		// gun are drawn after this pass, so it sits behind the flash either way).
		float pa = body * fade * uPuff;
		alpha = 1.0 - (1.0 - alpha) * (1.0 - pa * (1.0 - uPuffAdd));
		glow += pa * uPuffAdd;
		n = max(n, pn * body);
	}
	alpha = clamp(alpha, 0.0, 0.95);

	// Colour: the tint lit by the room. Dark smoke (soot) is just a dark tint with high density: it covers what is behind
	// it instead of lightening it. Sheen is an oily thin-film shimmer: hue bands that follow the folds and drift slowly.
	vec3 smoke = uTint * uLight * mix(0.8, 1.15, n);       // folds catch a little more light
	if (uSheen > 0.0)
	{
		float h = n * 2.6 + up * 1.4 + t * 0.08;
		vec3 film = 0.5 + 0.5 * cos(6.2832 * (h + vec3(0.0, 0.33, 0.67)));
		float sheenMask = uSheen * smoothstep(0.35, 0.8, n);   // shows on the folds, not evenly
		smoke = mix(smoke, film * uLight * max(0.5, dot(uTint, vec3(0.33)) + 0.4), sheenMask);
	}
	FragColor = vec4(mix(scene.rgb, smoke, alpha) + uTint * uLight * glow, scene.a);
}
