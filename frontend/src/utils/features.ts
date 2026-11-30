export type FeatureGroup =
  | 'Flow Information'
  | 'Forward Packet Information'
  | 'Backward Packet Information'
  | 'Packet Length Information'
  | 'Inter-Arrival Time Information'
  | 'TCP Flags'
  | 'Active and Idle Statistics'

export function groupFeature(feature: string): FeatureGroup {
  if (/IAT|Inter-Arrival/i.test(feature)) {
    return 'Inter-Arrival Time Information'
  }
  if (/(?:Flag Count|PSH Flags|URG Flags)$/i.test(feature)) {
    return 'TCP Flags'
  }
  if (/Active|Idle/i.test(feature)) {
    return 'Active and Idle Statistics'
  }
  if (/Packet Length|Average Packet|Avg .*Segment|Variance/i.test(feature)) {
    return 'Packet Length Information'
  }
  if (/^Fwd|Subflow Fwd|act_data_pkt_fwd/i.test(feature)) {
    return 'Forward Packet Information'
  }
  if (/^Bwd|Subflow Bwd/i.test(feature)) {
    return 'Backward Packet Information'
  }
  return 'Flow Information'
}
