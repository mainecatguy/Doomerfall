// Heat shimmer above a muzzle: each pixel reads the scene from a slightly shifted place. The shift is smooth noise that
// drifts upward like rising hot gas, faded out by a soft plume mask. Hot gas bends light by an angle, so the shift is the
// same in screen space whatever the depth behind it.

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float vnoise(vec2 p)
{
	vec2 i = floor(p), f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y) * 2.0 - 1.0;
}

void main()
{
	vec2 res = vec2(textureSize(InputTexture, 0));
	float aspect = res.x / res.y;
	vec2 d = (TexCoord - uMuzzle) * vec2(aspect, 1.0);      // offset from the muzzle, in screen heights
	float r = max(uRadius, 1e-4);
	float up = d.y / r;                                      // plume height in radii (up is +y)
	float width = 0.45 + 0.35 * clamp(up, 0.0, 2.5);         // the plume widens as it rises
	// Plume height follows strength: weak gas dissipates close to the muzzle, strong gas rises further.
	float len = 0.6 + 3.0 * clamp(uStrength, 0.0, 1.5);      // in radii
	float side = d.x / r / width;
	float mask = exp(-2.0 * side * side) * smoothstep(-0.3, 0.2, up)
	           * exp(-1.2 * max(up, 0.0) / len)                // thins out as it rises
	           * (1.0 - smoothstep(0.6 * len, len, up));       // gone by the top of the plume

	vec2 p = d / r * 3.0;
	float t = InputTime;
	vec2 rise = vec2(0.0, t * 2.2);                          // features drift upward
	vec2 n = vec2(vnoise(p * 1.0 - rise + vec2(0.0, 17.0)) + 0.5 * vnoise(p * 2.1 - rise * 1.7 + vec2(5.0, 3.0)),
	              vnoise(p * 1.0 - rise + vec2(31.0, 0.0)) + 0.5 * vnoise(p * 2.1 - rise * 1.7 + vec2(11.0, 7.0)));
	// Shifts under about half a pixel do not show, so weak gas is mainly a smaller, shorter plume, not a fainter one.
	float amp = uStrength > 0.0 ? uMaxShift * (0.6 + 0.4 * min(uStrength, 1.0)) * max(uStrength, 1.0) : 0.0;
	vec2 shift = n * mask * amp;
	FragColor = texture(InputTexture, TexCoord + shift / vec2(aspect, 1.0));
}
