import { Pressable, StyleSheet, Text, View } from "react-native";
import { useLocale } from "./useLocale";
import { colors } from "../theme";

export function LocalePicker() {
  const { locale, setLocale, t } = useLocale();
  return (
    <View style={styles.container} accessibilityLabel={t("Language")}>
      <Text style={styles.label}>{t("Language")}</Text>
      <View style={styles.options}>
        {(["en", "fr", "vi"] as const).map((option) => (
          <Pressable
            key={option}
            accessibilityRole="button"
            accessibilityState={{ selected: locale === option }}
            onPress={() => void setLocale(option)}
            style={[styles.option, locale === option && styles.active]}
          >
            <Text style={[styles.optionText, locale === option && styles.activeText]}>{option.toUpperCase()}</Text>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { marginBottom: 16 },
  label: { color: colors.muted, fontSize: 12, marginBottom: 6 },
  options: { flexDirection: "row", gap: 8 },
  option: { borderWidth: 1, borderColor: colors.border, borderRadius: 8, paddingVertical: 7, paddingHorizontal: 16, backgroundColor: colors.surface },
  active: { borderColor: colors.accent, backgroundColor: colors.accent },
  optionText: { color: colors.ink, fontWeight: "600" },
  activeText: { color: "#fff" },
});
