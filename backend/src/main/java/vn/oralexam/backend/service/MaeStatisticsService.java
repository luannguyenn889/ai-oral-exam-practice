package vn.oralexam.backend.service;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import vn.oralexam.backend.DTO.response.MaeStatisticsResponse;
import vn.oralexam.backend.DTO.response.PracticeRecordResponse;

@Service
@Transactional(readOnly = true)
public class MaeStatisticsService {

    private final PracticeRecordService practiceRecordService;

    public MaeStatisticsService(PracticeRecordService practiceRecordService) {
        this.practiceRecordService = practiceRecordService;
    }

    public MaeStatisticsResponse computeMaeStatistics(
            UUID instructorId,
            boolean isAdmin,
            UUID courseIdFilter
    ) {
        List<PracticeRecordResponse> records = practiceRecordService.getInstructorRecords(
                instructorId,
                isAdmin,
                courseIdFilter,
                false
        );

        int totalRecords = records.size();
        int needsReviewCount = (int) records.stream()
                .filter(PracticeRecordResponse::needsHumanReview)
                .count();

        List<PracticeRecordResponse> reviewed = records.stream()
                .filter(r -> r.reviewedByInstructor()
                        && r.totalScore() != null
                        && r.instructorScore() != null)
                .toList();

        if (reviewed.isEmpty()) {
            return new MaeStatisticsResponse(
                    totalRecords,
                    0,
                    needsReviewCount,
                    null,
                    null,
                    null,
                    null,
                    null,
                    null,
                    buildDistribution(List.of()),
                    List.of(),
                    List.of()
            );
        }

        double sumAbs = 0.0;
        double sumSigned = 0.0;
        double sumSquared = 0.0;
        double maxDev = 0.0;
        int within05 = 0;
        int within10 = 0;

        List<MaeStatisticsResponse.ScorePair> pairs = new ArrayList<>(reviewed.size());
        Map<String, List<PracticeRecordResponse>> byCourseMap = new LinkedHashMap<>();

        for (PracticeRecordResponse r : reviewed) {
            double ai = r.totalScore();
            double gv = r.instructorScore();
            double diff = round2(ai - gv);
            double absDiff = round2(Math.abs(diff));

            sumAbs += absDiff;
            sumSigned += diff;
            sumSquared += diff * diff;
            if (absDiff > maxDev) {
                maxDev = absDiff;
            }
            if (absDiff <= 0.5) {
                within05++;
            }
            if (absDiff <= 1.0) {
                within10++;
            }

            pairs.add(new MaeStatisticsResponse.ScorePair(
                    r.id(),
                    r.studentName(),
                    r.courseCode() != null ? r.courseCode() : "N/A",
                    r.questionTitle(),
                    round2(ai),
                    round2(gv),
                    diff,
                    absDiff,
                    r.reviewedAt()
            ));

            String courseKey = r.courseId() != null
                    ? r.courseId().toString()
                    : (r.courseCode() != null ? r.courseCode() : "UNKNOWN");
            byCourseMap.computeIfAbsent(courseKey, k -> new ArrayList<>()).add(r);
        }

        int n = reviewed.size();
        double mae = round2(sumAbs / n);
        double bias = round2(sumSigned / n);
        double rmse = round2(Math.sqrt(sumSquared / n));
        double within05Rate = round1((within05 * 100.0) / n);
        double within10Rate = round1((within10 * 100.0) / n);

        // Sắp xếp danh sách cặp điểm theo độ lệch giảm dần để nổi bật các bài lệch lớn
        pairs.sort(Comparator.comparingDouble(MaeStatisticsResponse.ScorePair::absDiff).reversed());

        List<MaeStatisticsResponse.CourseMaeBreakdown> courseBreakdowns = new ArrayList<>();
        for (List<PracticeRecordResponse> group : byCourseMap.values()) {
            PracticeRecordResponse sample = group.get(0);
            int gn = group.size();
            double gAbs = 0.0;
            double gSigned = 0.0;
            int gWithin10 = 0;
            for (PracticeRecordResponse item : group) {
                double d = item.totalScore() - item.instructorScore();
                double ad = Math.abs(d);
                gAbs += ad;
                gSigned += d;
                if (ad <= 1.0) {
                    gWithin10++;
                }
            }
            courseBreakdowns.add(new MaeStatisticsResponse.CourseMaeBreakdown(
                    sample.courseId(),
                    sample.courseCode() != null ? sample.courseCode() : "N/A",
                    sample.courseName() != null ? sample.courseName() : "Học phần",
                    gn,
                    round2(gAbs / gn),
                    round2(gSigned / gn),
                    round1((gWithin10 * 100.0) / gn)
            ));
        }
        courseBreakdowns.sort(Comparator.comparingDouble(MaeStatisticsResponse.CourseMaeBreakdown::mae).reversed());

        return new MaeStatisticsResponse(
                totalRecords,
                n,
                needsReviewCount,
                mae,
                bias,
                rmse,
                round2(maxDev),
                within05Rate,
                within10Rate,
                buildDistribution(pairs),
                courseBreakdowns,
                pairs
        );
    }

    private List<MaeStatisticsResponse.MaeBucket> buildDistribution(List<MaeStatisticsResponse.ScorePair> pairs) {
        int b1 = 0; // 0 - 0.5
        int b2 = 0; // 0.5 - 1.0
        int b3 = 0; // 1.0 - 2.0
        int b4 = 0; // > 2.0

        for (MaeStatisticsResponse.ScorePair p : pairs) {
            double ad = p.absDiff();
            if (ad <= 0.5) {
                b1++;
            } else if (ad <= 1.0) {
                b2++;
            } else if (ad <= 2.0) {
                b3++;
            } else {
                b4++;
            }
        }
        int total = pairs.size();
        return List.of(
                new MaeStatisticsResponse.MaeBucket("0 – 0.5đ", b1, total > 0 ? round1(b1 * 100.0 / total) : 0.0),
                new MaeStatisticsResponse.MaeBucket("0.5 – 1.0đ", b2, total > 0 ? round1(b2 * 100.0 / total) : 0.0),
                new MaeStatisticsResponse.MaeBucket("1.0 – 2.0đ", b3, total > 0 ? round1(b3 * 100.0 / total) : 0.0),
                new MaeStatisticsResponse.MaeBucket("> 2.0đ", b4, total > 0 ? round1(b4 * 100.0 / total) : 0.0)
        );
    }

    private double round2(double v) {
        return Math.round(v * 100.0) / 100.0;
    }

    private double round1(double v) {
        return Math.round(v * 10.0) / 10.0;
    }
}
