// Heat in the air, kept from frame to frame (a Buffer shader: HeatPrev is its own last output). Red holds heat
// density, about 1 at the source. Each frame the heat rises, spreads a little, fades, and moves with view turns; the gun
// then adds heat along the path of its source segment since the last frame, thinned by 1/sqrt(pixels moved), so a
// moving gun leaves weaker trails instead of gaps or a dragged plume.

float segDist(vec2 p, vec2 a, vec2 b, float aspect)
{
	vec2 pa = (p - a) * vec2(aspect, 1.0);
	vec2 ba = (b - a) * vec2(aspect, 1.0);
	float t = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-8), 0.0, 1.0);
	return length(pa - ba * t);
}

void main()
{
	vec2 res = vec2(textureSize(HeatPrev, 0));
	float aspect = res.x / res.y;
	float dt = clamp(InputTimeDelta, 0.0, 0.1);
	vec2 px = 1.0 / res;

	vec2 src = TexCoord - uViewShift - vec2(0.0, uRise * dt);
	float h = 0.0;
	if (src.x >= 0.0 && src.x <= 1.0 && src.y >= 0.0 && src.y <= 1.0)
	{
		float c = texture(HeatPrev, src).r;
		float s = 0.25 * (texture(HeatPrev, src + vec2(px.x * 1.5, 0.0)).r + texture(HeatPrev, src - vec2(px.x * 1.5, 0.0)).r
		                + texture(HeatPrev, src + vec2(0.0, px.y)).r + texture(HeatPrev, src - vec2(0.0, px.y)).r);
		h = mix(c, s, clamp(dt * 6.0, 0.0, 1.0));
	}
	h *= exp(-uFade * dt);

	if (uInject > 0.0)
	{
		float moved = max(length((uSource.xy - uSourcePrev.xy) * res), length((uSource.zw - uSourcePrev.zw) * res));
		float d = 1e3;
		for (int i = 0; i <= 4; i++)
		{
			float t = float(i) / 4.0;
			d = min(d, segDist(TexCoord, mix(uSourcePrev.xy, uSource.xy, t), mix(uSourcePrev.zw, uSource.zw, t), aspect));
		}
		float th = max(uThickness, 1e-4);
		float g = exp(-(d * d) / (th * th));
		// Added at the fade rate, so a still source holds density near 1 where it sits.
		h += uInject * g * min(uFade * dt * 4.0, 1.0) / sqrt(1.0 + moved);
	}
	FragColor = vec4(clamp(h, 0.0, 1.5), 0.0, 0.0, 1.0);
}
