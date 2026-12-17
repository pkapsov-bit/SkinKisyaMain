package com.kisiki.kisya;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

import java.io.BufferedReader;

import java.util.*;

/** Читает assets/kisya/model/girl.txt: часть и 4 вершины (x y z u v nx ny nz). */
final class SkinModel {
    private static final ResourceLocation MODEL = new ResourceLocation(Kisya.ID, "model/girl.txt");
    private static final ResourceLocation TEXTURE = new ResourceLocation(Kisya.ID, "textures/entity/girl.png");
    private static Map<String, List<float[]>> parts;

    private static Map<String, List<float[]>> load() {
        Map<String, List<float[]>> map = new HashMap<>();
        try (BufferedReader in = Minecraft.getInstance().getResourceManager().openAsReader(MODEL)) {
            String line;
            while ((line = in.readLine()) != null) {
                String[] s = line.trim().split(" ");
                float[] q = new float[s.length - 1];
                for (int i = 1; i < s.length; i++) q[i - 1] = Float.parseFloat(s[i]);
                map.computeIfAbsent(s[0], k -> new ArrayList<>()).add(q);
            }
        } catch (Exception e) {
            throw new IllegalStateException("Cannot load " + MODEL, e);
        }
        return map;
    }

    /** Сдвигает точку (в пикселях модели): так гнутся ткань и волосы. */
    interface Bend {
        void apply(float[] xyz);
    }

    static void render(String part, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        render(part, pose, buffers, light, overlay, null);
    }

    /** PoseStack должен стоять в точке вращения части тела. */
    static void render(String part, PoseStack pose, MultiBufferSource buffers, int light, int overlay, Bend bend) {
        if (parts == null) parts = load();
        VertexConsumer out = buffers.getBuffer(RenderType.entityCutoutNoCull(TEXTURE));
        Matrix4f m = pose.last().pose();
        Matrix3f n = pose.last().normal();
        float[] p = new float[3];
        for (float[] q : parts.getOrDefault(part, List.of())) {
            for (int v = 0; v < 4; v++) {
                int i = v * 8;
                p[0] = q[i];
                p[1] = q[i + 1];
                p[2] = q[i + 2];
                if (bend != null) bend.apply(p);
                out.vertex(m, p[0] / 16f, p[1] / 16f, p[2] / 16f)
                        .color(255, 255, 255, 255)
                        .uv(q[i + 3], q[i + 4])
                        .overlayCoords(overlay)
                        .uv2(light)
                        .normal(n, q[i + 5], q[i + 6], q[i + 7])
                        .endVertex();
            }
        }
    }
}
